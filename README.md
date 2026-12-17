<div align="center">

# Embodied Post-Training

### Robotics defines the potential. Learning realizes it.

**🤖 Three robot bodies · 🎛️ Two search algorithms · 🧠 One learning protocol**

English · [简体中文](README.zh-CN.md) · [📄 Preprint](docs/paper.pdf) · [Reproduce the results](docs/reproduction.md) · [RoboTwin application](https://github.com/lianni0125-hub/ept-robotwin)

</div>

**What if a robot could learn without rediscovering what robotics already knows?** A walking controller can already coordinate a step. When a push knocks the robot off course, the next question is which adjustment will help, how to verify it, and when to trust it again.

Embodied Post-Training (EPT) starts with an operational controller. Engineers expose bounded controls. The learner chooses trials, commits to a candidate before confirmation, and retains a correction with its conditions of use. The implementations here run on CPU without neural pretraining.

| Panda · Pick and place | Go1 · Lateral push | OpenLoong · Balance |
|:---:|:---:|:---:|
| [![Panda](docs/panda.gif)](docs/panda.gif) | [![Go1](docs/go1.gif)](docs/go1.gif) | [![OpenLoong](docs/openloong.gif)](docs/openloong.gif) |
| [Simulation demo · MP4](docs/panda.mp4) | Matched replay | Matched replay |

Default on the left, verified setting on the right. Selected examples, with [provenance and model credits](docs/media.md).

## ⚡ Same success count, 821 fewer interactions

Across 90 paired simulation requests per method, EPT used **38.44% fewer calls** than fixed-budget search under their respective stopping rules. Both solved 42 requests, with 41 successes in common.

| Procedure | Successes | Simulator calls | Missing observations |
|:---|---:|---:|---:|
| Default | 3/90 | 90 | 0 |
| Fixed alternative | 13/90 | 90 | 0 |
| Random search | 36/90 | 2,082 | 4 |
| Fixed-budget search | 42/90 | 2,136 | 7 |
| **EPT** | **42/90** | **1,315** | **1** |

A call is one requested simulator execution. The count includes diagnosis, exploration, confirmation, rechecking and final evaluation when performed. Missing observations remain in the denominator. The comparison measures interactions, not elapsed time or electricity. [Results by robot and condition](docs/matrix.png)

## 🔬 Follow one decision

In the [Go1 example](docs/learning.png), the robot tried the default twice. It explored 15 joint settings, selected trial 12, confirmed it twice, then checked the default and the stored setting after restart. A separate execution determined success. **22 calls, including the cost of earning and checking the experience.**

![Go1 knobs, search and verification](docs/learning.png)

## 🧭 What can the robot learn?

The hardware constrains what is physically possible. The controller supplies skills. A **knob** exposes one interpretable degree of freedom within a skill. The solver influences which settings can be found within a budget. Memory determines which adjustments remain available. [Potential space diagram](docs/potential.png) · [Proposed planning interface](docs/planning.png)

| Body | Controls | Feedback available to the learner |
|---|---|---|
| Panda | Gripper effort | Marked-scene camera error and travel, finger gap |
| Go1 | Frequency, step length, clearance, height, width bias | Inertial motion and tilt estimates |
| OpenLoong | Five coordination and damping profiles | Arm tracking error and tilt |

The [continuous solver](ept/continuous.py) handles Panda and Go1. The [discrete solver](ept/discrete.py) compares humanoid profiles. The [shared protocol](ept/policy.py) separates proposing a change from deciding it deserves a place in memory. Each body learns its own settings.

## 🧠 When is experience worth keeping?

All 39 stored records in the main study passed rechecking after restart and contributed to 39 successful requests. In a separate [retrieval study](docs/retrieval.png), the agent reused 45/45 records in reference conditions and rejected all 45 in conditions unresolved during development. Rejection prevented unsupported reuse but solved none of those 45 requests.

In a five-request Go1 sequence across ten blocks, retaining experience raised successes from **31 to 36 out of 50** and cut calls from **1,017 to 541**. The latest record sufficed. In a different study with up to two records, query costs fell from 582 to 242, but acquisition took another 407 calls. At that horizon, the library had yet to pay for itself.

> Could embodied intelligence scale through the structured accumulation of validated experience? The next test is whether broader coverage repays the cost of building and maintaining memory.

## 🚀 Run it on CPU

```sh
git clone https://github.com/lianni0125-hub/embodied-post-training.git
cd embodied-post-training
python -m pip install -r requirements.txt
python -m examples.learn
python -m examples.go1
python reproduce.py
python replay.py
python -m unittest discover -s tests
```

Use a fresh Python 3.12 environment. The first example is synthetic. The second replays recorded Go1 feedback. This release includes the main learner, all five main procedures, evaluation measurements and analysis tables. Replaying recorded feedback needs no simulator. Recreating fresh physical trajectories requires separate simulation environments and controllers. [Coverage and file guide](docs/reproduction.md)

## 💬 Questions

**Is this parameter tuning?** Search is one part. EPT also decides whether to begin, when to stop, whether independent checks justify storage, and whether to use the record again.

**Is this reinforcement learning?** Both can learn from interaction. EPT specifies a controller adaptation and memory protocol. It leaves the choice of solver open and makes no claim of mathematical separation from all RL formulations.

**Can it work with a VLA or a world model?** A planner could propose a task through a checked interface. The controller would still own execution and safety constraints. This integration and real-hardware transfer remain future work.

## 📚 Research and applications

- Anni Li (2026). [Proposing Embodied Post-Training: A Framework for Robot Learning through Controller Adaptation](docs/paper.pdf). [Citation](CITATION.cff)
- [EPT on RoboTwin](https://github.com/lianni0125-hub/ept-robotwin) applies the idea to a separate visual manipulation task with Pixel Code Policy. Its scores are separate from the framework experiments.

[MIT for original code](LICENSE) · [Attribution and data scope](NOTICE.md)
