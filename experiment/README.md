# 只带两条曲线，能把节气和朔算到哪一步？

这是给 [6tail/lunar-python](https://github.com/6tail/lunar-python/tree/8c9d14d6a239d9888f1e43c6b7cc66335faf9359) 维护者复核的独立实验。项目原代码、测试和打包配置都没改。先看一个很容易复现的例子，再决定要不要看后面的算法。

## 一分钟试算

从这个分支的仓库根目录开始。实测环境为 Linux ARM64、CPython 3.12.16。使用 Python 标准库，不联网。

```sh
cd experiment
python3 -BS -m lunar_precision 2030
python3 -BS verify.py
```

第一条命令会打印事件名、UTC+08 原始时刻、直接舍入的秒和直接舍入的分钟。找到芒种这一行。

```text
芒种 2030-06-05T22:44:29.976425+08:00 2030-06-05 22:44:30 2030-06-05 22:44
```

这两个显示值都从原始值算。若先把 29.976425 秒舍入成 30 秒，再从 30 秒进位，结果就成了 22:45。仅 2026–2099 年的 1,776 个节气里就有 [11 个这样的例子](results/rounding.txt)。判定日界或交节先用未取整的时刻。

```python
from datetime import date
from lunar_precision import events, lunar_date, solar_date

for event in events(2097):
    if event.name == "朔" and event.beijing.month == 8:
        print(event.beijing, event.rounded("minute"))

print(lunar_date(date(2097, 8, 7)))  # (2097, 6, 30)
print(solar_date(2057, 8, 30))      # 2057-09-28
```

只想运行时，复制 [lunar_precision](lunar_precision/) 目录即可。6 个 Python 文件和两份系数共 117,091 字节。也可以执行 `python3 -BS package.py`，在当前目录生成或覆盖 LunarPrecision.pyz，再运行 `python3 -I -S LunarPrecision.pyz 2097`。本次打包为 110,599 字节，压缩器版本可能影响体积。星历、制表依赖和对照 CSV 都不进入运行包。

## 这两条曲线是怎么来的

- [制表](generate/make.py)时用 [DE442s](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442s.bsp) 和 [ERFA 计算路径](generate/astro.py)取得地心视黄经。按 TT 均匀采样，太阳一天一次，月日视黄经差半天一次。先减去平均角运动，保留周期变化，在计算区间之外平滑收尾，再做傅里叶变换、定点量化和压缩。制表输入没有节气日期、朔日日期或用来评分的星历结果。
- [查询](lunar_precision/angles.py)时先核对数据摘要，首次调用还原网格，之后复用。在相邻 32 个点之间插值，以割线法求太阳视黄经每过 15° 和月日视黄经差过 0° 的时刻。若超出范围或未收敛会报错。另取每条曲线 4,096 个不在网格上的时刻，最大相位差折成平均运动时间约为 [24、37 微秒](results/offgrid.txt)。这些点检验插值，不能检验星历本身。
- [时间换算](lunar_precision/events.py)保留 TT，再按 [USNO 分段表](https://maia.usno.navy.mil/ser7/tai-utc.dat)和 [TT 与 TAI 的关系](https://maia.usno.navy.mil/information/eo-values)换到固定 UTC+08。现有 28 个生效节点，首个在 1972 年。按 [GB/T 33661-2017](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=E107EA4DE9725EDF819F33C60A44B296) 第 5.2 条不计未正式发布的闰秒。依 [IERS C72](https://datacenter.iers.org/data/html/bulletinc-072.html)，最后已知 TAI−UTC 为 37 秒，所以远期暂按 69.184 秒换算。若公告改变，需更新时差表和参考数据再检验。不能把 [CGPM 第 5 号决议](https://www.bipm.org/en/cgpm-2026/resolution-5)中 UT1 与 UTC 的允许差值上限直接拿来换算。
- [置闰和月长](lunar_precision/months.py)按未取整的北京时间日期算，朔日为初一，冬至所在月为十一月，两个冬至月相隔 13 个月时取首个无中气月置闰。负数表示闰月。事件支持 1972–2099 年，双向农历转换限于 1972-12-06 至 2099-12-11，含两端。没有对未覆盖的日期静默切换模型。

## 怎么核对精度

参照路径为 [Skyfield 1.53 + DE440s](generate/reference.py)，候选为 DE442s 派生的均匀网格。两种实现分开求根，使用同一组时差规则，两份 JPL 星历也有共同的数据来源。下表衡量模型间差异，不是对实际未来天象的误差保证，也不代表官方颁历。不同实现和不同量化档位在研究过程中做过比较，本表是全区间回测，不是盲测。

| 北京时间年份 | 节气分钟相同 | 朔分钟相同 | 节气最大时差 | 朔最大时差 |
| --- | ---: | ---: | ---: | ---: |
| 1972–2011 | 960/960 | 495/495 | 0.681 ms | 0.226 ms |
| 2012–2026 | 360/360 | 185/185 | 0.667 ms | 0.281 ms |
| 2027–2099 | 1,752/1,752 | 903/903 | 1.311 ms | 0.298 ms |
| 合计 | 3,072/3,072 | 1,583/1,583 | 1.311 ms | 0.298 ms |

相对同一参照，4,655 个事件未取整时差逐一小于原库精算公式的结果。原库的朔时使用 msaLonT 精算再扣 ΔT 加八小时，不把只返回日期的 calcShuo 当作时刻。节气使用 saLonT 精算。另核对了原库实际输出。上游默认版本没有被改动。

| 整秒不一致的两项 | DE440s + Skyfield | 轻量版 |
| --- | --- | --- |
| 2019-08-30 朔 | 18:37:08.499951 | 18:37:08.500192 |
| 2026-02-18 雨水 | 23:51:55.499942 | 23:51:55.500581 |

直接读取 DE442s 的结果也在半秒线的另一侧。与同一 DE442s 不压缩的计算相比，全部事件的日、取整秒、直接取整分钟均相同，节气最大差 29 微秒，朔最大差 37 微秒。详见[运行包复核](results/release.txt)。

- [逐项对照](results/comparison.csv)的 old_abs_us、new_abs_us 都相对 DE440s 参照，vs_de442_us 是轻量版与原始 DE442s 路径之间的差，单位微秒。日期均为北京时间。[统计表](results/summary.csv)的误差单位为毫秒，2026–2099 行与相邻区间重叠，不参与合计。
- [节气](data/term.csv)与[朔](data/moon.csv)按名称和角度序号 k 对齐。ref 为 Skyfield，original 为原库精算，sync 为仅同步寿星系数，time_only 仅替换时标，de442、de440 分别为用 ERFA 路径和两份星历计算的对照。[分步结果](results/methods.csv)的 MAE 和 max 单位为秒。
- [原始输出](results/computed.csv)中 tt 为无时区 TT 日历读数，beijing 带时区，second 和 minute 分别取整。[无参考表运行](results/standalone.txt)与[带表验证](results/assessment.txt)产生的 computed.csv 摘要相同。
- 从 [USNO 月表](https://maia.usno.navy.mil/ser7/deltat.data)截取 2012 年 1 月至 2026 年 10 月的 178 个样本。在月初按观测 ΔT 估算 TT 采样，均方根差由[原表](results/delta-original.txt)的 0.630 秒降至[同步表](results/delta-synced.txt)的 0.042 秒。[寿星 #14](https://github.com/sxwnl/sxwnl/pull/14)仅处理分段系数。对 2012–2026 年 360 个节气，分钟匹配由 357 降至 356。这是单独的对照，不是轻量版的运行依赖。

## 为什么没把它换进原来的 API

```sh
# 在 experiment 下执行，输出目录须为新目录
python3 -BS verify.py --full --output ../local-results
```

先读取同一分支中未改动的原库和测试，复制到临时目录，按模式启动新的 Python 进程，最后检查源码和测试摘要。实验的退出码为零表示复现了记录中的成功和失败两类结果。强制替换的子进程确实返回 1，失败计数、测试名和原始断言均保留。若要单独看失败的返回码，可从仓库根目录执行 `PYTHONPATH=.:experiment python3 -BS experiment/checks/forced.py`（POSIX shell）。

| 模式 | 原有测试通过 | 改变的部分 |
| --- | ---: | --- |
| [两个入口共存](results/legacy.txt) | 248/248 | 旧接口不变，独立查询 |
| [只换朔](results/profile-moon.txt)或[只换节气归日](results/profile-days.txt) | 各 248/248 | 仍有日期与时刻不一致的风险 |
| [只换时间尺度](results/profile-clock.txt) | 247/248 | 大雪 |
| [只换太阳视黄经求解结果](results/profile-model.txt) | 244/248 | 旧 ΔT 不变 |
| [强制用轻量结果](results/forced.txt) | 244/248 | 年表建好前注入三处函数 |

四条 [原测试](../test/JieQiTest.py) 的原值与新值为白露 2012 年 13:29:01 → 13:29:00、冬至 2022 年 05:48:12 → 05:48:13、芒种 2025 年 17:56:32 → 17:56:31、大雪 2050 年 06:41:54 → 06:41:59。[逐层实测](results/details.txt)中 test2 和 test8 取的是公历锚年的上一年。白露、大雪两项最早来自[秒数进位修复](https://github.com/6tail/lunar-python/commit/96e17121371009a524728d11c93d5a97119e27d5)，后续在[同步寿星](https://github.com/6tail/lunar-python/commit/035f4be04851d23624933a1e3606108c237c474b)和[更换 ΔT](https://github.com/6tail/lunar-python/commit/e460c48bdea4f0a2e62bf7f90a118136d55c2f41)时，部分预期秒值也改过。这里没有调整原断言。

[月表实验](results/calendar.txt)将轻量结果接入临时进程的旧库，在 46,752 天中只有 2097-08-07 到 09-05 的 30 天农历日期变化，往返都能还原。另在完整冬至区间用独立入口验证 1,571 个月、47 个闰月、46,392 天。两项范围不同。

[下游实验](results/downstream-compare.txt)以未压缩 DE442s 路径作强制替换，旧库在秒级读取时和本次轻量结果一致。统计较早时刻前一秒、较早时刻、较晚时刻前一秒和较晚时刻。2,283 个节气整秒变化，1,143 个节令影响月柱交界，其中 97 个立春影响年柱。193/358 是对部分交界样本反查的返回列表差异，不是漏日数，搜索上限还取决于运行年份。另按顺推方向在较早交接前 24 小时取样，469/1,143 个 sect=2 起运时刻变化。[只换一条路径](results/calendar_probe-days.txt)会造成 2084 年春分归日和时刻分属两天。新入口本身不提供八字或起运计算。

## 从原始文件重建

[重建说明](generate/README.md)列出软件版本、数据来源和校验。运行和复核已附结果只需标准库，重新制表才需要星历和开发依赖。运行日志来自隔离的 Linux ARM64、Python 3.12.16，临时目录统一记作 `<sandbox>`。测试时间和内存随设备变化。原型未声称支持全部平台、所有历史年份、正式历书或全部派生 API。
