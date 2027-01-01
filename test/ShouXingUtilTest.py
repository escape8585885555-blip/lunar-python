# -*- coding: utf-8 -*-
import unittest
from lunar_python.util import ShouXingUtil


class ShouXingUtilTest(unittest.TestCase):
    def test_delta_t_continuity(self):
        # 以秒为单位检查各段左极限与下一段起点，包括 2050 年的外推起点。
        for year in (2016, 2020, 2024, 2028, 2032, 2036, 2040, 2044, 2048, 2050):
            with self.subTest(year=year):
                self.assertAlmostEqual(ShouXingUtil.dtCalc(year - 1e-7),
                                       ShouXingUtil.dtCalc(year), delta=1e-6)

    def test_delta_t_midpoints(self):
        # 寿星默认系数在 t=5 的值，分别覆盖四年段和两年段。
        self.assertAlmostEqual(68.97430629, ShouXingUtil.dtCalc(2018))
        self.assertAlmostEqual(70.84000367, ShouXingUtil.dtCalc(2049))
