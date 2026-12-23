# 参考文献、方法与预训练来源声明

本项目核心主线与创新实验 **`E1–E16` 及 `E8d`** 全程严格遵循**零外部预训练权重（Zero External Pretraining）**原则，所有神经网络策略均从随机初始化从头训练；仅在响应课程第 14 周（12-09 迁移学习专题）的专项对照实验 **`E17`** 中引入公开预训练权重并按课程规范在下方显式声明来源与可训练范围。项目直接依据或对照的公开论文、仿真平台、预训练权重与统计工具列出如下：

## 1. 仿真平台与机器人环境

1. **MuJoCo**: Todorov, E., Erez, T., & Tassa, Y. (2012). *MuJoCo: A physics engine for model-based control*. IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS).（本项目版本：`mujoco 3.3.7`）
2. **robosuite**: Zhu, Y., Wong, J., Mandlekar, A., Martín-Martín, R., Joshi, A., Nasiriany, S., & Zhu, Y. (2020). *robosuite: A Modular Simulation Framework and Benchmark for Robot Learning*. arXiv:2009.12293.（本项目版本：`robosuite 1.5.2`，`Lift`、`TwoArmHandover` 及同栈自建 `PushTSingleEnv`）

## 2. 模仿学习方法、世界模型与自认证路由

3. **ACT (Action Chunking with Transformers)**: Zhao, T. Z., Kumar, V., Levine, S., & Finn, C. (2023). *Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware*. Robotics: Science and Systems (RSS).
4. **Diffusion Policy**: Chi, C., Feng, S., Du, Y., Xu, Z., Cousineau, E., Burchfiel, B., & Song, S. (2023). *Diffusion Policy: Visuomotor Policy Learning via Action Diffusion*. Robotics: Science and Systems (RSS).
5. **Flow Matching (OT-CFM)**: Lipman, Y., Chen, R. T. Q., Ben-Hamu, H., Nickel, M., & Le, M. (2023). *Flow Matching for Generative Modeling*. ICLR.
6. **CoordConv**: Liu, R., Lehman, J., Molino, P., Petroski Such, F., Frank, E., Sergeev, A., & Yosinski, J. (2018). *An Intriguing Failing of Convolutional Neural Networks and the CoordConv Solution*. NeurIPS.
7. **ResNet & GroupNorm**: He, K., Zhang, X., Ren, S., & Sun, J. (2016). *Deep Residual Learning for Image Recognition*. CVPR; Wu, Y., & He, K. (2018). *Group Normalization*. ECCV.
8. **Vision Transformer (ViT)**: Dosovitskiy, A., et al. (2021). *An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale*. ICLR.
9. **Spatial Softmax & Visuomotor Policy**: Levine, S., Finn, C., Darrell, T., & Abbeel, P. (2016). *End-to-End Training of Deep Visuomotor Policies*. JMLR.
10. **Robomimic (BC-RNN / LSTM-GMM)**: Mandlekar, A., et al. (2021). *What Matters in Learning from Offline Human Demonstrations for Robot Manipulation*. CoRL.
11. **Magnitude Pruning (E11 边缘剪枝基准)**: Han, S., Pool, J., Tran, J., & Dally, W. (2015). *Learning both Weights and Connections for Efficient Neural Networks*. NeurIPS.
12. **Split-Conformal Prediction & Shrinkage Covariance (E15 `SC-PR-ACT`)**: Vovk, V., Gammerman, A., & Shafer, G. (2005). *Algorithmic Learning in a Random World*; Angelopoulos, A. N., & Bates, S. (2023). *Conformal Prediction: A Gentle Introduction*. Foundations and Trends in ML; Ledoit, O., & Wolf, M. (2004). *A Well-Conditioned Estimator for Large-Dimensional Covariance Matrices*. JMVA.
13. **JEPA & World Action Models (E16 `WAM-ACT`)**: Assran, M., et al. (2023). *Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture (I-JEPA)*. CVPR; Pathak, D., et al. (2017). *Curiosity-Driven Exploration by Self-Supervised Prediction (ICM/IDM)*. ICML.

## 3. 外部预训练权重显式声明（仅限 E17 迁移学习与单目深度对照实验）

14. **ImageNet-1K 预训练骨干（`E17` Part A）**: `torchvision.models.resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)`（11.18M 骨干参数，仅用于 `E17b–e` 与随机初始化 `E17a` 的五路受控迁移学习与 BatchNorm 统计量漂移陷阱审计，不参与 `E1–E16`）。
15. **Depth Anything V2 Small（`E17` Part B）**: Yang, L., Kang, B., Huang, Z., Zhao, Z., Xu, X., Feng, J., & Zhao, H. (2024). *Depth Anything V2*. NeurIPS（HuggingFace 权重 `depth-anything/Depth-Anything-V2-Small-hf`，24.79M 参数，推理期全程冻结，用于评估零硬件深度传感器条件下单目伪深度替代物理深度相机的边界与延迟）。

## 4. 统计检验与软件栈

16. **Wilson Score Interval**: Wilson, E. B. (1927). *Probable inference, the law of succession, and statistical inference*. JASA.
17. **McNemar Exact Test**: McNemar, Q. (1947). *Note on the sampling error of the difference between correlated proportions or percentages*. Psychometrika.
18. **核心软件栈**: Python 3.11/3.12、PyTorch 2.x、TorchVision、Transformers、NumPy、SciPy、h5py、Matplotlib、pytest、python-docx、python-pptx。
