# 从 128 年到 1,000 年，曲线还原的误差有多大？

这是 [#45](https://github.com/6tail/lunar-python/issues/45) 的补充实验。原来的 [128 年版](../experiment/README.md) 仍可单独复跑。两份实验都放在库外，原库的安装、算法和测试保持原样。

最有意思的一项差异出现在 2792 年白露。轻量版给出 03:46:30.008927，同一份 DE441 用 Skyfield 算是 03:46:29.999161。相差不到 0.01 秒，直接舍入到分钟却一个是 03:47，一个是 03:46。[全部跨分钟的例子](results/exceptions.csv)都保留了。

## 试一下

在本分支的 millennium 目录下执行。请勿把两个实验目录同时加入 Python 搜索路径，二者都使用 lunar_precision 这个模块名。

```sh
python3 -BS -m lunar_precision 3027
python3 -BS verify.py
```

第一条命令列出年内事件及其北京时间、整秒和整分钟。第二条命令会在临时目录从源码打包，移走临时源码副本，使用打包文件复算全部事件、核对表格、检查 1,000 个冬至月间隔和原库共存。需要整个仓库，包括原库及测试。加上 `--output ../my-results` 可将输出保存到一个新目录。所有检查使用断言，不要开 -O。

平常查询只需 [lunar_precision](lunar_precision/) 的源码和两份压缩系数，或者运行 `python3 -BS package.py` 在当前目录生成 Millennium.pyz，再运行 `python3 -I -S Millennium.pyz 2327`。打包脚本会覆盖同名文件。没有打包验证 CSV、原始星历或第三方依赖。用标准库即可查询任意覆盖年份的节气、朔，以及两个事件之间的连续角度。

```python
from datetime import datetime
from lunar_precision import events, longitude_tt

# 输入是 TT，不是当地钟表读数。返回太阳视黄经、日月视黄经差，单位为度。
print(longitude_tt(datetime(2527, 1, 1, 12)))
for event in events(2792):
    if event.name == "白露":
        print(event.tt, event.beijing, event.rounded("minute"))
```

## 三种对照分别说明什么

实验覆盖 2027–3027 年，共 1,001 个公历年。2027 年单独留在样本中，含 24 个节气和 13 次朔。下表的三个窗口都从 2028 年 1 月 1 日开始，分别取完整的 300、500、1,000 年，不能相加。

| 年份 | 节气 / 朔 | 同一 DE441 路径直接求解，最大差（节气 / 朔） | 同一 DE441 另用 Skyfield，最大差（节气 / 朔） | 后者整分钟不一致 |
| --- | ---: | ---: | ---: | ---: |
| 2028–2327 | 7200 / 3710 | 0.476 / 0.564 ms | 4.190 / 0.550 ms | 0 |
| 2028–2527 | 12000 / 6184 | 0.476 / 0.564 ms | 6.535 / 0.550 ms | 0 |
| 2028–3027 | 24000 / 12368 | 0.543 / 0.648 ms | 13.111 / 0.779 ms | 2 |

1. **只看压缩和求解。** 用 DE441、ERFA 和 jplephem 直接求根，与标准库版逐项对照。1,000 年窗口内 36,368 个事件全部同日、同分钟，有 3 个节气和 1 次朔的整秒显示不同。直接求解器的停止阈值为估计时间残差 0.3 ms，更严的 0.01 和 0.04 ms 阈值在部分样本上没有收敛，未用这些运行给结果背书。另用 [cross.py](generate/cross.py) 在 36,405 个轻量版 TT 时刻的前后各 1 ms 重新求视黄经，逐项检查目标角度是否夹在中间。[原始向量复核](results/rebuild.txt)中全部夹住了目标。
2. **换一种实现。** Skyfield 1.53 载入同一星历，独立扫描约五天一步的区间，定位每次交节和合朔。1,000 年窗口内节气有 93 项、朔有 1 项整秒不同。跨分钟的两次为 2792 年白露和 2976 年大暑。没有跨日。
3. **再换星历。** 用 DE440 和 Skyfield 复核到 2649 年。300 年窗口内有 1 次朔的分钟不同，500 年内累计有 4 次，日期一致。不能用这项比较覆盖 3027 年。另列出了 2027–2099 年的 DE442s 对照。[JPL 论文](https://ssd.jpl.nasa.gov/doc/de440_de441.html)说明 DE440 与 DE441 的月球模型有差别。它们共享部分观测数据，各项结果均不能当作独立的未来观测真值。

[逐项时刻](results/predicted.csv) · [分组统计](results/summary.csv) · [差异清单](results/exceptions.csv) · [验证日志](results/verify.txt) · [原库共存](results/legacy.txt)

## 运行成本与边界

- 两个系数文件为 46,690 和 143,334 字节。本次压缩包 196,195 字节（191.6 KiB），打包大小可能随压缩工具版本变化。隔离环境为 Linux ARM64，CPython 3.12.16，1 核。首次调用约 1.3 秒，首次调用阶段进程峰值约 62 MiB。体积小不表示启动时没有开销。
- 运行时从压缩频谱还原连续的角度函数，查询时求根，不存每一年的结果。每条曲线另有 16,384 个随机非网格测试点。最大相位差折成平均运动时间约 0.479 和 0.608 ms。
- TT 是计算的时间尺度。为比较，所有输出按 TT−UTC 恒为 69.184 秒再加 8 小时的同一假设生成。该值来自今天的 [TAI−UTC](https://maia.usno.navy.mil/ser7/tai-utc.dat) 与 [TT 换算关系](https://maia.usno.navy.mil/information/eo-values)，没有预言 3027 年的民用时间制度。日界按原始时刻划分。整秒和整分钟分别取整。若时间政策改变，应更新换算并重算月序。
- 用 Skyfield 对照时间按冬至与中气规则另建月序，核对了 12,369 个农历月、369 个闰月及 365,264 个日期的双向换算。覆盖完整冬至区间的 2027-11-28 至 3027-12-19。范围外明确报错。没有接管八字或起运等接口。
- 共存检查运行上游 [8c9d14d](https://github.com/6tail/lunar-python/tree/8c9d14d6a239d9888f1e43c6b7cc66335faf9359) 的 248 项测试，0 跳过。共存检查只验证旧行为未受影响，不等同于把本模块替换进原库。

## 数据和重建

[重建步骤与数据来源](generate/README.md) · [运行时求解器](lunar_precision/angles.py) · [复核脚本](checks/verify.py)

`data/excerpt.csv` 是同源 DE441 直接求解，`ind-full.csv` 和 `ind-de440.csv` 是两份 Skyfield 对照，`de442s.csv` 为近年参照。按类别和时序配对，检查数量、连续事件序号和配对距离。输入文件的 utc8 为上述情景下北京时间，tt 为自 J2000 起算的天数。输出 predicted.csv 的 TT 列是 TT 日历时刻，UTC+8 列含固定时区。summary.csv 的时差单位为毫秒，exceptions.csv 的有符号差为微秒。check.npz 只存三列随机时刻及对应残差数组，复核时用标准库读取，不反序列化 Python 对象。
