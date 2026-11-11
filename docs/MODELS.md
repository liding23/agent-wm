# Model integration status

Status below reflects deployment records available on 2026-11-11. Only the baseline archive and idle process/GPU state were freshly checked that day; model inference checks were not rerun.

| Model | Evidence | Remaining integration |
|---|---|---|
| Cosmos 2.5 | Three-environment observation, prediction and actual-action checks; cached prediction peak memory about 5.9 GiB in the recorded check | Candidate planning and reviewed closed-loop comparison |
| Cosmos 3 Nano | Official 17-frame, 320×240, 5 Hz action sample; four-GPU loading and inference with safety components | 10D action representation and LADDER adapter |
| Ctrl-World | DROID 899 sample, six history frames, two consecutive prediction segments | Unified observation/action/planning interface |
| JEPA-WMs | DINOv3 ViT-L encoding, three-step action-conditioned prediction and image decoding | LADDER action and observation adapter |
| PointWorld | small-droid and large-droid+behavior checkpoints; synthetic RGB-D / 1,024-point / ten-step forward checks | Real RGB-D and robot geometry integration; full input validation |

Model outputs and validation JSON remain under each model's server outputs directory. Native demonstrations are not benchmark evaluations. The small synthetic PointWorld check does not establish performance at 12,000 points.

Cosmos 3's 10D action encoding must not be treated as Cosmos 2.5's 7D action input. For every model, verify axes, reference frame, units, gripper state, horizon and actual executor behavior before comparing scores.
