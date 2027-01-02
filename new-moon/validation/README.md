# 从星历重建参照和外部对照

日常核对只需[上一级的三条命令](../README.md)。下面的程序用于从外部输入复算，按需运行。请在仓库根目录准备 Python 3.12 环境，把各自需要的资料放入本机 inputs 目录。不要提交输入文件或生成的 extra.bin。

## 参照数据

- [JPL / NAIF 行星星历目录](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/)提供 de440s.bsp、de440.bsp、de441_part-1.bsp。[Park 等，2021](https://ssd.jpl.nasa.gov/doc/de440_de441.html)说明了 DE440 与 DE441 的观测数据和月球阻尼假设。它们有共同的拟合数据。
- 主参照只用 de440s.bsp，SHA256 为 c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2。扩展区间用 de440.bsp，SHA256 为 a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5。
- [reference.py](reference.py)先按不超过五天的步长扫描日月视黄经差过零，再逐次细化并核对根前后 1 毫秒的符号。时间按 TT 计算。UTC+8 列只用于对照取整，不推算未来闰秒。单独分解日月黄经时统一加入 ERFA nut06a 的章动经度。参考时刻保留微秒方便复查，不能据此解读天文精度。
- 在干净的环境按以下顺序执行。所有输出文件请使用新路径。另一平台的浮点函数可能影响末位或影响 CSV 字节摘要，比对时优先看时差、样本数量和退步分组。

```sh
python3 -m pip install -r new-moon/validation/requirements.txt
mkdir -p local-report
python3 new-moon/validation/reference.py inputs local-report/reference.csv
python3 -BS new-moon/verify.py --reference local-report/reference.csv --out local-report
```

## 300 项从哪里来

理论依据为 J. Chapront 和 G. Francou 的 [The lunar theory ELP revisited. Introduction of new planetary perturbations](https://doi.org/10.1051/0004-6361:20030529)，A&A 404, 735–742 (2003)。论文中的 ELP/MPP02、激光测月与 DE405/406 对照为理论背景。300 项、3,000 字节、时差与测时都是本实验的结果。

本地另备 ytliu0 整理的 [elp_main.long](https://github.com/ytliu0/ElpMpp02/blob/e25e08f6082a3f3211b3d14e062d935558ad3ea6/elp_main.long) 和 [elp_pert.longT0](https://github.com/ytliu0/ElpMpp02/blob/e25e08f6082a3f3211b3d14e062d935558ad3ea6/elp_pert.longT0)，请取对应提交的原始文本。两份输入和派生表的 SHA256 都写在 [elp.py](elp.py) 里。上游项目标注 GPL-3.0，原始数据和派生表的再分发条件尚未核清，仓库不附这三份文件。

只考虑常振幅候选。以 [ELP 变量的排列](https://github.com/ytliu0/ElpMpp02/blob/e25e08f6082a3f3211b3d14e062d935558ad3ea6/ElpMpp02.cpp#L265-L337)和日月基本角的二次近似，组成每项相位与角频率。排除与库内月球黄经零阶频率绝对值相距不超过 0.008 弧度/儒略世纪的项，按振幅取前 300 项，主问题 57 项、摄动 243 项。频率近似匹配不保证理论上完全独立。正弦项的振幅、相位、一次和二次系数分别按 10⁶、10⁴、5×10⁴、10⁷ 缩放后取整，小端格式 HH I h 共 10 字节。振幅用角秒，角度用弧度，时间用儒略世纪。末次修正另更新一次相对角速度。两项变化同时启用。

```sh
python3 -BS new-moon/validation/elp.py inputs inputs/extra.bin
python3 -BS new-moon/verify.py --extra inputs/extra.bin
python3 -BS new-moon/compatibility.py --extra inputs/extra.bin
python3 -BS new-moon/benchmark.py timing-extra --extra inputs/extra.bin
python3 new-moon/validation/outside.py inputs local-report/outside.csv
```

最后一条另需 de440.bsp。[扩展对照](../results/outside.csv)用 jplephem 与 ERFA，计入光行时、光行差、岁差和章动，采用日期真黄道，未单列各行星引力偏折。与 Skyfield 主参照处理细节不同。

## 核查 9.94 天周期

[摄动表第 254 行](https://github.com/ytliu0/ElpMpp02/blob/e25e08f6082a3f3211b3d14e062d935558ad3ea6/elp_pert.longT0#L254)的角度组合为两倍日月平距角，加月球平近点角，减两倍金星平黄经，再加两倍地月质心平黄经，另计表中常相位。原振幅 5.4459437377666833 × 10⁻⁸ 弧度，约 11.233 毫角秒。

除上述两份 ELP 输入，需 de440.bsp 和 de441_part-1.bsp。本地验证为减少传输，只按原 SPK 记录截取 DE441 第一部分中覆盖所需时段的太阳、地月质心、地球、月球四段。复跑可直接使用完整原文件。

```sh
python3 new-moon/validation/projection.py inputs local-report/projection.csv
```

[投影脚本](projection.py)把日月黄经差的剩余偏差去除三次趋势，在上述给定相位的正弦上计算点积，再除以该正弦的平方和。主列 plain_mas 直接用库内全项模型。另列 background_mas 重现早期探索时扣除[固定背景](background.py)的做法。背景来自此前对 1001 至 3000 年随机位置的经验拟合，两个版本的求朔代码都不读取它。remaining_mas 与三列 RMS 用这组背景检查加项和反号对照。

[实算记录](../results/projection.csv)中，1301 至 1900 年每两天取一次，共 109,573 个位置。1901 至 2600 年改用 DE440，共 127,835 个位置，另在每个完整两天窗口随机取一次。plain_mas 三个结果分别为 11.240847、11.216240、11.219847 毫角秒。该检验可能混入相邻频率的影响，也没有使用独立观测；不据此证明每个候选项的因果关系。
