# 从星历重建系数与参照数据

只是使用原型或复核仓库里的 CSV 时，无需执行本页命令。以下步骤在 CPython 3.12.16、Linux ARM64 上验证。离线计算时没有挂载个人目录或使用账号，未把原始 BSP、安装包、虚拟环境放入仓库。

## 输入

将 [DE440s](https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp) 和 [DE442s](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442s.bsp) 存放在同一目录，保留小写文件名。[JPL/NAIF 目录校验值](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_checksums.txt)列出 MD5。脚本还会比对本次文件的 SHA-256。

|文件|本次 SHA-256|
|---|---|
|de440s.bsp|c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2|
|de442s.bsp|54d97562a5b094d298b1b8eafa5a2e17e3e010ce85e1a366d07f003ad159323c|

[时间表](../data/tai.dat)来自 [USNO](https://maia.usno.navy.mil/ser7/tai-utc.dat)，只使用 1972 年起各行。[另一份月度数据](../data/deltat.data)是 [USNO ΔT](https://maia.usno.navy.mil/ser7/deltat.data) 的 2012-01 至 2026-10 截面，供 verify.py 的参数比较使用。

从仓库根目录，在独立的 Python 环境下运行：

```sh
python3 -m pip install -r experiment/generate/requirements.txt
OPENBLAS_NUM_THREADS=1 python3 -B experiment/generate/rebuild.py /path/to/ephemerides
```

依赖装好后可断网。程序在临时目录制表，结束后清理，不改原库。与本环境不同的数学库、CPU、压缩库可能造成末位差异，若摘要不一致，程序会停止，不会自动接受新表。若要查看这些中间文件，可在空目录放入 de442s.bsp、[astro.py](astro.py)、[make.py](make.py)，运行 `python3 make.py`。生成 solar7.bin 和 moon7.bin 对应 [solar.bin](../lunar_precision/solar.bin) 和 [moon.bin](../lunar_precision/moon.bin)，另有两份非网格对照点。打包后的程序只读这两份系数和时差规则。

## 三个独立步骤

1. [make.py](make.py) 只用 DE442s 和星历计算代码。TT 日相对 J2000，从 −16600 取至 43400（不含）。[astro.py](astro.py) 使用 TT 到 TDB 的近似转换、地心至目标的光行时、光行差、岁差章动和日期真黄道。减掉线性运动，分别换算成平均运动的等效秒。两端各 6000 天做平滑过渡，在工作区间外补零，用实数 FFT 分解。复系数实部、虚部分别乘 10⁷ 量化为小端整数，再按字节平面重排和 zlib 压缩。运行模块逆变换和插值，不含按事件写入的答案。
2. [reference.py](reference.py) 用 Skyfield 1.53 和 DE440s 另算参照。先以约五天的步长确定区间，再求黄经交点，检查两侧 1 毫秒处的符号。初步窗口留有时差余量，脚本中的固定偏移只供标记和交叉检查。[compute.py](compute.py) 从 TT 重新按有效期换算每个瞬间，并核对 ERFA 的 TAI−UTC 表。数值收敛的尺度不等于实际天文精度。
3. [rebuild.py](rebuild.py) 先复核两份压缩文件的摘要，再加载参照和上游源码。只在临时副本用 [sync.py](../checks/sync.py) 取 [寿星默认系数](https://github.com/sxwnl/sxwnl/blob/6e13df012838cc37b0b61bd4518c2028c56eceb0/src/eph0.js#L233-L270)，不启用备用节点。重算 term.csv 和 moon.csv 中各列，复核事件序号、名称、数量和时刻。重复构建的 CSV 时刻允许相差至多 5 微秒，这个容差仅用于数据重建，与日界判定、分钟取整或上游断言无关。

[本次重建记录](../results/rebuild.txt) · [非网格检查](../results/offgrid.txt) · [返回实验说明](../README.md)
