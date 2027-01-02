# 重新制表和计算对照值

查节气或复核仓库所附的数据不需要这一步。建议先看[使用方法](../README.md)。以下是重建所需的大文件和开发依赖，未打进运行包。

## 准备数据

从 millennium 目录开始，用单独的 Python 3.12 环境安装 [requirements.txt](requirements.txt)。本次运行环境为 Linux ARM64、CPython 3.12.16。下载阶段需要 curl 和网络。用一个新的目录保存星历和临时块。

```sh
python3 -m pip install -r generate/requirements.txt
mkdir kernels
(
  cd kernels
  python3 ../generate/extra.py excerpt
  python3 ../generate/extra.py full
  curl -fL https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440.bsp -o de440.bsp
  curl -fL https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442s.bsp -o de442s.bsp
)
OPENBLAS_NUM_THREADS=1 python3 -B generate/rebuild.py kernels
```

[extra.py](extra.py) 只针对 [JPL DE441 第二卷](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de441_part-2.bsp) 的布局，使用 HTTP 分段读取，不是通用 SPK 裁剪器。excerpt.bsp 取太阳、地月质心、地球和月球，full.bsp 增加木星和土星质心供 Skyfield 计算视位置。full 也只是摘录。按段核对首末记录的中心时刻和摘录内容的 SHA-256，没有声称核对过未下载的整卷。其余两个完整 BSP 对照了 [NAIF 公布的摘要](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_checksums.txt)。四个输入的 SHA-256 固定在 [rebuild.py](rebuild.py) 里。

## 离线阶段

1. [sample.py](sample.py) 读取 excerpt.bsp，以 J2000 TT 为零点，从 −4000 天开始，取 393216 天的均匀网格。ERFA 处理时间换算、光行差、黄道坐标和章动。在太阳视黄经和月日视黄经差中扣除各自平均角运动，得到等效时间余量。随机留出点使用固定种子，另外计算。
2. [build.py](build.py) 太阳用整天网格，月日差用半天网格。两端各用 13500 天渐变区，求实数傅里叶谱，实部和虚部分别按 1000000 和 1250000 的尺度量化（分别指太阳和月日差）。相邻频率做两轮差分，按字节平面重排，再用 bzip2 压缩。生成阶段不读事件时刻、对照 CSV 或任何指定日期。系数摘要与 [metadata.py](../lunar_precision/metadata.py) 对照，非网格点在 [check.npz](../data/check.npz)。
3. [benchref.py](benchref.py) 和 [astro.py](astro.py) 用 ERFA 与 jplephem 直接计算同源时刻及 DE442s 短区间对照。[independent.py](independent.py) 使用 Skyfield 在 DE441 和 DE440 上独立搜索。重建脚本逐行核对事件类别、次序、数量和时刻，复算容差 10 微秒，只用于比较两次生成。解算结果和压缩系数可能受底层数学库及平台差异影响，不应以修改已存数据来消除偏差。
4. [cross.py](cross.py) 从 [成品输出](../results/predicted.csv) 读 TT，在每个时刻前后 1 ms 重新算角度，验证符号。日志里的 False 表示太阳，True 表示月日差。这里核对的是与所选模型相符，不能证明未来的物理或民用时间准确度。

[本次重建记录](../results/rebuild.txt)中的四份参考数据最大重算差均为零。原型使用时不会调用本目录的脚本。制作和复核没有使用签名凭证、云端任务或对外部署。
