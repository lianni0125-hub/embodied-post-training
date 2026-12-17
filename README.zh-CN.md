<div align="center">

# Embodied Post-Training · 具身后训练

### Robotics defines the potential. Learning realizes it.

**🤖 三种机器人 · 🎛️ 两种搜索算法 · 🧠 同一套学习协议**

[English](README.md) · 简体中文 · [📄 预印本](docs/paper.pdf) · [复现实验结果](docs/reproduction.md) · [RoboTwin 应用](https://github.com/lianni0125-hub/ept-robotwin)

</div>

**机器人已经会走路了，为什么还要从头学走路？** 一阵侧推让它偏离方向，真正值得学习的或许是该怎样调整步态、如何验证调整有效，以及下次遇到类似情况时，能不能继续用。

EPT 从已经能工作的控制器出发。工程师开放有限且有明确含义的旋钮，机器人自己试探、选定候选、用新的证据确认，再把经验和适用条件一起保存。这里的学习程序可在 CPU 上运行，无需神经网络预训练。

| Panda 抓放 | Go1 抗侧推 | 青龙保持平衡 |
|:---:|:---:|:---:|
| [![Panda](docs/panda.gif)](docs/panda.gif) | [![Go1](docs/go1.gif)](docs/go1.gif) | [![青龙](docs/openloong.gif)](docs/openloong.gif) |
| [仿真演示 · MP4](docs/panda.mp4) | 配对重放 | 配对重放 |

左边使用默认设置，右边调用经过验证的经验。动图为选取的案例，[查看来源和重放说明](docs/media.md)。

## ⚡ 成功次数相同，少用 821 次交互

每种方法面对相同的 90 个仿真请求。按各自的停止规则，EPT 比固定预算搜索少用 **38.44%** 的交互。双方各成功 42 次，其中 41 次是共同成功。

| 方法 | 成功次数 | 仿真调用 | 观测缺失 |
|---|---:|---:|---:|
| 默认设置 | 3/90 | 90 | 0 |
| 预设替代方案 | 13/90 | 90 | 0 |
| 随机搜索 | 36/90 | 2,082 | 4 |
| 固定预算搜索 | 42/90 | 2,136 | 7 |
| **EPT** | **42/90** | **1,315** | **1** |

每请求仿真器执行一次就计一次调用。诊断、探索、确认、复核和终局执行均按实际发生计入，缺测也保留在分母里。这里衡量交互数量，耗时和能耗需要另测。[分机器人、分条件结果](docs/matrix.png)

## 🔬 跟着机器狗学一次

Go1 先用默认步态试了两次，接着联合探索五个旋钮。第 15 次试探后，搜索停下，锁定第 12 次的设置。随后两次独立确认，重启后再检查默认能力和旧经验，最后交给独立裁判。**总计 22 次调用，学会和重新确认都有成本。**

![五个旋钮、主动试探及经验验证](docs/learning.png)

## 🧭 潜力空间到底由什么决定？

硬件约束物理可能性，控制器提供现成技能。**旋钮**决定技能中哪些部分允许调整，求解器影响有限预算下能找到什么，经验库决定什么能留下来。各环节都可以单独检查和改进。[潜力空间示意图](docs/potential.png) · [未来规划接口](docs/planning.png)

| 机器人 | 可调整的旋钮 | 学习端获得的反馈 |
|---|---|---|
| Panda | 夹爪力度倍率 | 标记场景下的相机误差与移动距离、指间距 |
| Go1 | 步频、步长、抬脚高度、身体高度、宽度偏移 | 惯性传感器估计的位移与倾斜 |
| 青龙 | 五组协调与阻尼方案 | 手臂跟踪误差与倾斜 |

机械臂和机器狗使用[连续搜索](ept/continuous.py)，人形使用[离散竞争](ept/discrete.py)。它们分别学习适合自己身体的参数，共享的是[如何决定试探、确认、保存与复用的协议](ept/policy.py)。

## 🧠 经验什么时候值得留下？

主实验保存的 39 条经验全部通过重启复核，贡献了 39 次成功。在另一项[复用实验](docs/retrieval.png)中，参考条件下 45 次全部复用，开发期未解决的挑战条件下 45 次全部拒用。拒用避免了缺乏支持的调用，但这 45 次任务仍未完成。

Go1 的连续任务实验有十组，每组五次请求。保留经验后，成功数从 **31/50 提升到 36/50**，调用从 **1,017 降至 541**。这个实验只保留最近一条就足够了。另一项最多保留两条经验的实验中，查询从 582 次降到 242 次，但前期建库用了 407 次。在这段使用周期里，建库成本还没收回。

> 具身智能能否通过结构化地积累已验证经验来扩展？一个值得继续研究的问题是，经验覆盖范围扩大后，复用收益能否持续超过建库与维护成本。

## 🚀 在 CPU 上试一下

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

建议使用独立的 Python 3.12 环境。第一个例子是合成教学场景，第二个重放 Go1 的历史反馈。仓库包含主实验学习程序、五种方法、终局测量和结果表。离线复算和决策重放无需安装仿真器。生成新的物理轨迹还需要独立的仿真环境和底层控制器。[复现范围与文件说明](docs/reproduction.md)

## 💬 常见问题

**这就是调参吗？** 搜索参数是其中一环。EPT 还规定何时开始、何时停止、什么证据足以入库，以及下次该不该用。

**这算强化学习吗？** 两者都可以从交互中学习。EPT 关注控制器适应和经验管理流程，允许更换求解器。我们没有主张它在数学上与所有强化学习形式互斥。

**能接 VLA 或世界模型吗？** 可以探索让上层模型通过受约束的接口提出任务，执行和安全限制仍由控制系统管理。这一方向与实机迁移都留待后续验证。

## 📚 论文与应用

- Anni Li (2026). [Proposing Embodied Post-Training: A Framework for Robot Learning through Controller Adaptation](docs/paper.pdf). [引用信息](CITATION.cff)
- [EPT on RoboTwin](https://github.com/lianni0125-hub/ept-robotwin) 将 EPT 与 Pixel Code Policy 结合，用于视觉抓放。该应用的成绩单独报告。

[自研代码 MIT 许可](LICENSE) · [署名及数据说明](NOTICE.md)
