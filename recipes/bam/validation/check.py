"""Independent BAM checks using upstream actuator and pendulum implementations."""
import argparse,json
from types import SimpleNamespace
import numpy as np
import torch
from bam.model import load_model
from bam.actuator import TorchBackend


def main():
 p=argparse.ArgumentParser();p.add_argument('--device',default='cuda:0');p.add_argument('--stage',choices=['actuator','math','pendulum'],default='math');args=p.parse_args()
 assert args.device.startswith('cuda') and torch.version.hip and torch.cuda.is_available(),'HIP GPU required; CPU fallback is not accepted'
 torch.cuda.set_device(args.device)
 result={'device':str(torch.cuda.get_device_name()),'torch':torch.__version__,'hip':torch.version.hip,'stage':args.stage,'status':'PENDING_VALIDATION'}
 records=[]
 if args.stage in {'actuator','math'}:
  # Deterministic diagnostic inputs; these are not recorded hardware trajectories.
  for motor in ['xl330','xl330m288t-MG']:
   ref=load_model(motor_name=motor,model='m6');gpu=load_model(motor_name=motor,model='m6');gpu.actuator.backend=TorchBackend()
   q=np.linspace(-0.5,0.5,257,dtype=np.float32);dq=np.linspace(-4,4,257,dtype=np.float32);target=np.full_like(q,0.1)
   c=ref.actuator.compute_control(target,q,dq,0.005);t=ref.actuator.compute_torque(c,True,q,dq)
   qg=torch.as_tensor(q,device=args.device);vg=torch.as_tensor(dq,device=args.device);tg=torch.as_tensor(target,device=args.device)
   cg=gpu.actuator.compute_control(tg,qg,vg,0.005);torque=gpu.actuator.compute_torque(cg,True,qg,vg)
   assert cg.is_cuda and torque.is_cuda
   np.testing.assert_allclose(cg.cpu().numpy(),c,rtol=2e-5,atol=2e-6);np.testing.assert_allclose(torque.cpu().numpy(),t,rtol=2e-5,atol=2e-6)
   friction_error=None
   if args.stage=='math':
    from bam.mjlab import BamActuator
    external=np.linspace(-0.2,0.2,257,dtype=np.float32)
    fref,_=ref.compute_frictions(t,external,dq)
    coeff=torch.exp(-(torch.abs(vg/gpu.dtheta_stribeck.value)**gpu.alpha.value))
    fg=BamActuator._compute_friction_budget(SimpleNamespace(_bam_model=gpu),torque,torch.as_tensor(external,device=args.device),coeff)
    np.testing.assert_allclose(fg.cpu().numpy(),fref,rtol=2e-5,atol=2e-6)
    assert torch.isfinite(fg).all().item() and torch.all(fg>=0).item()
    friction_error=float(np.max(np.abs(fg.cpu().numpy()-fref)))
   off=gpu.actuator.compute_torque(cg,False,qg,vg);assert torch.count_nonzero(off).item()==0
   assert torch.isfinite(torque).all().item()
   records.append({'motor':motor,'model':'m6','samples':257,'max_friction_abs_error':friction_error,'max_torque_abs_error':float(np.max(np.abs(torque.cpu().numpy()-t))),'voltage_unit':'V','torque_unit':'Nm'})
  result['status']='ACTUATOR_MATH_PASS' if args.stage=='math' else 'ACTUATOR_CONTROL_TORQUE_PASS'
 else:
  import warp as wp
  from bam.mjlab import Simulator as GPUSimulator
  from bam.mujoco import Simulator as CPUSimulator
  assert not wp.get_device(args.device).is_cpu
  # Upstream BAM Pendulum scene, driven by a bounded diagnostic step command.
  log={'mass':0.05,'arm_mass':0.01,'length':0.1,'kp':32.0,'vin':5.0,'dt':0.005,
       'entries':[{'position':0.0,'speed':0.0,'goal_position':0.1,'torque_enable':True} for _ in range(64)]}
  ref=load_model(motor_name='xl330',model='m6');cpu=CPUSimulator(ref).rollout_log(log)
  gpu=GPUSimulator(motor_name='xl330',model='m6',device=args.device).rollout_logs([log,log])
  q=np.asarray(gpu[0]);v=np.asarray(gpu[1]);assert q.shape==(2,64) and v.shape==(2,64)
  assert np.isfinite(q).all() and np.isfinite(v).all();assert np.max(np.abs(q[:,1:]))>1e-6
  np.testing.assert_allclose(q[0],q[1],rtol=1e-5,atol=1e-6)
  # GPU lacks CPU noslip. Report differences for review; do not invent equivalence.
  result['cpu_reference_status']='CPU_ONLY';result['position_max_abs_difference_rad']=float(np.max(np.abs(q[0]-np.asarray(cpu[0]).reshape(-1))))
  result['status']='GPU_STEPPED_PENDING_NUMERICAL_REVIEW';records.append({'scene':'bam.testbench_mujoco.Pendulum','envs':2,'steps':64,'dt':0.005,'parameters':{k:v for k,v in log.items() if k!='entries'}})
 result['checks']=records;torch.cuda.synchronize();print('BAM_RESULT_JSON='+json.dumps(result))

if __name__=='__main__':main()
