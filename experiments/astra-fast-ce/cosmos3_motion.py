"""Prepare raw Bridge 10D development inputs from frozen candidate flange paths."""
import argparse
import json
from pathlib import Path

import numpy as np

# Cosmos Framework BridgeOrigLeRobotDataset, revision a3fb3469. Input to this
# conversion is already a flange pose. Do not apply its raw TCP offset twice.
KINEMATICS_TO_OPENCV = np.array([[0,0,1],[-1,0,0],[0,-1,0]], dtype=float)


def raw_bridge_actions(plan):
    poses = np.array(plan["sampled_canonical_flange_poses"], dtype=float)
    openness = np.asarray(plan["sampled_openness"], dtype=float)
    if poses.shape != (len(openness),4,4) or len(poses) < 2:
        raise ValueError("Need a pose and gripper reading at every sample")
    if not np.isfinite(poses).all() or not np.all((openness >= 0) & (openness <= 1)):
        raise ValueError("Invalid candidate pose or gripper range")
    poses[:, :3, :3] = poses[:, :3, :3] @ KINEMATICS_TO_OPENCV
    delta = np.linalg.solve(poses[:-1], poses[1:])
    rot6 = delta[:, :3, :2].transpose(0,2,1).reshape(-1,6)
    actions = np.column_stack((delta[:, :3, 3],rot6,openness[1:]))
    # Independently reconstruct each delta from the two columns published to
    # the model. This tests handedness, flattening order and the frame convention.
    rebuilt = np.repeat(np.eye(4)[None],len(actions),axis=0)
    rebuilt[:, :3, 3] = actions[:, :3]
    x, y = actions[:,3:6], actions[:,6:9]
    rebuilt[:, :3, :3] = np.stack((x,y,np.cross(x,y)),axis=-1)
    np.testing.assert_allclose(poses[:-1] @ rebuilt, poses[1:], atol=1e-5, rtol=0)
    return actions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = json.loads(args.inputs.read_text())
    for task, case in cases.items():
        for index, src in enumerate(case["candidates"]):
            plan = json.loads(Path(src["wm_input.json"]["path"]).read_text())
            actions = raw_bridge_actions(plan)
            dest = args.output / task / f"candidate-{index}"
            dest.mkdir(parents=True, exist_ok=True)
            (dest/"raw-actions.json").write_text(json.dumps(actions.tolist()))
            print(task,index,actions.shape)

if __name__ == "__main__":
    main()
