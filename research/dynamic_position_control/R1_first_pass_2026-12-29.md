# R1 单步预测误差首轮实证（2026-12-29）

依据预注册 E_R_research_2026-12-29.md §4；近似路径同E系列，2015—2026历史探索，非真正样本外。信号收盘、次开执行。t-1模型外推t，过去60误差RMS（至少40）；固定两级50/100，不更改资产选择。5日标签为至多5个实际连续持仓开盘区间，退出截断，缺失及末端不完整排除；MAE为执行起点相对开盘最低净值而非日内最低价。ES10/CDaR使用最差ceil(10%/5%)观测均值，独立高水位回撤含末端未恢复事件；maxUnderwater为观测区间数。风险资产平均敞口，防御保持满仓，现金零息，6bp，历史缺失18区间仍沿用E近似重建；没有精确生产复现。波动率附加基准为过去20日对数收益RMS，以当期持仓正beta历史最近252观测、至少60的90分位触发，分期重置，仅探索性对照。CI为2,000次年度块重采样，触发组相对未触发组下一执行区间跌幅>=2%的概率差（百分点），未多重校正。未完成等收益前沿、Q90对照及滚动模型验证。完整结果见下列JSON，原始输入仍在Supabase；本次未归档独立脚本与逐日路径。

```json
{
  "date": "2026-12-29",
  "rows": 2872,
  "riskDays": 2411,
  "invalid": 18,
  "positive": 2359,
  "pool": 2315,
  "result": {
    "2026": {
      "base": {
        "cagr": 174.53,
        "mdd": -36.41,
        "cdar": -34.1,
        "top10": -9.68,
        "maxUnderwater": 118,
        "calmar": 4.793,
        "sharpe": 2.095,
        "exp": 100,
        "cuts": 0,
        "avoid": 0,
        "miss": 0,
        "upRetained": 100,
        "turn": 79
      },
      "pool": {
        "n": 191,
        "episodes": 36,
        "mean": 0.596,
        "es10": -5.512,
        "down2": 20.4,
        "n5": 176,
        "mean5": 1.252,
        "mae5p10": -6.821,
        "mae5ge5": 16.5
      },
      "rules": {
        "z1": {
          "hit": {
            "n": 35,
            "episodes": 12,
            "mean": 0.133,
            "es10": -4.03,
            "down2": 11.4,
            "n5": 35,
            "mean5": 1.515,
            "mae5p10": -3.396,
            "mae5ge5": 5.7
          },
          "other": {
            "n": 156,
            "episodes": 31,
            "mean": 0.699,
            "es10": -5.77,
            "down2": 22.4,
            "n5": 141,
            "mean5": 1.186,
            "mae5p10": -6.977,
            "mae5ge5": 19.1
          },
          "strategy": {
            "cagr": 170.14,
            "mdd": -33.88,
            "cdar": -31.74,
            "top10": -8.49,
            "maxUnderwater": 140,
            "calmar": 5.022,
            "sharpe": 2.113,
            "exp": 90.84,
            "cuts": 35,
            "avoid": 15.39,
            "miss": 17.72,
            "upRetained": 94.27,
            "turn": 79.09
          },
          "fixed": {
            "cagr": 152.55,
            "mdd": -33.56,
            "cdar": -31.38,
            "top10": -8.85,
            "maxUnderwater": 118,
            "calmar": 4.546,
            "sharpe": 2.088,
            "exp": 90.84,
            "cuts": 191,
            "avoid": 17.94,
            "miss": 28.36,
            "upRetained": 90.84,
            "turn": 72.84
          }
        },
        "z2": {
          "hit": {
            "n": 10,
            "episodes": 6,
            "mean": 0.033,
            "es10": -1.584,
            "down2": 0,
            "n5": 10,
            "mean5": 1.158,
            "mae5p10": -2.125,
            "mae5ge5": 0
          },
          "other": {
            "n": 181,
            "episodes": 35,
            "mean": 0.627,
            "es10": -5.644,
            "down2": 21.5,
            "n5": 166,
            "mean5": 1.257,
            "mae5p10": -6.882,
            "mae5ge5": 17.5
          },
          "strategy": {
            "cagr": 173.55,
            "mdd": -36.59,
            "cdar": -34.33,
            "top10": -9.64,
            "maxUnderwater": 118,
            "calmar": 4.743,
            "sharpe": 2.093,
            "exp": 97.38,
            "cuts": 10,
            "avoid": 3.17,
            "miss": 3.33,
            "upRetained": 98.92,
            "turn": 83
          },
          "fixed": {
            "cagr": 168.13,
            "mdd": -35.6,
            "cdar": -33.33,
            "top10": -9.44,
            "maxUnderwater": 118,
            "calmar": 4.722,
            "sharpe": 2.094,
            "exp": 97.38,
            "cuts": 191,
            "avoid": 5.13,
            "miss": 8.1,
            "upRetained": 97.38,
            "turn": 77.25
          }
        },
        "count2": {
          "hit": {
            "n": 28,
            "episodes": 8,
            "mean": 0.439,
            "es10": -4.484,
            "down2": 7.1,
            "n5": 28,
            "mean5": 2.226,
            "mae5p10": -3.041,
            "mae5ge5": 3.6
          },
          "other": {
            "n": 163,
            "episodes": 34,
            "mean": 0.622,
            "es10": -5.625,
            "down2": 22.7,
            "n5": 148,
            "mean5": 1.067,
            "mae5p10": -6.911,
            "mae5ge5": 18.9
          },
          "strategy": {
            "cagr": 159.07,
            "mdd": -34.34,
            "cdar": -31.89,
            "top10": -9.31,
            "maxUnderwater": 118,
            "calmar": 4.632,
            "sharpe": 2.034,
            "exp": 92.67,
            "cuts": 28,
            "avoid": 11.49,
            "miss": 17.64,
            "upRetained": 94.3,
            "turn": 79.07
          },
          "fixed": {
            "cagr": 156.85,
            "mdd": -34.13,
            "cdar": -31.93,
            "top10": -9.02,
            "maxUnderwater": 118,
            "calmar": 4.595,
            "sharpe": 2.09,
            "exp": 92.67,
            "cuts": 191,
            "avoid": 14.35,
            "miss": 22.69,
            "upRetained": 92.67,
            "turn": 74.07
          }
        },
        "mean3": {
          "hit": {
            "n": 30,
            "episodes": 9,
            "mean": 0.55,
            "es10": -4.484,
            "down2": 6.7,
            "n5": 30,
            "mean5": 2.572,
            "mae5p10": -3.034,
            "mae5ge5": 3.3
          },
          "other": {
            "n": 161,
            "episodes": 34,
            "mean": 0.604,
            "es10": -5.625,
            "down2": 23,
            "n5": 146,
            "mean5": 0.98,
            "mae5p10": -6.93,
            "mae5ge5": 19.2
          },
          "strategy": {
            "cagr": 153.16,
            "mdd": -34.15,
            "cdar": -32.37,
            "top10": -9.29,
            "maxUnderwater": 118,
            "calmar": 4.485,
            "sharpe": 1.993,
            "exp": 92.15,
            "cuts": 30,
            "avoid": 11.8,
            "miss": 20.05,
            "upRetained": 93.52,
            "turn": 80.07
          },
          "fixed": {
            "cagr": 155.62,
            "mdd": -33.97,
            "cdar": -31.77,
            "top10": -8.97,
            "maxUnderwater": 118,
            "calmar": 4.581,
            "sharpe": 2.089,
            "exp": 92.15,
            "cuts": 191,
            "avoid": 15.38,
            "miss": 24.31,
            "upRetained": 92.15,
            "turn": 73.72
          }
        },
        "ret2": {
          "hit": {
            "n": 27,
            "episodes": 17,
            "mean": -0.051,
            "es10": -6.807,
            "down2": 33.3,
            "n5": 26,
            "mean5": 2.083,
            "mae5p10": -7.733,
            "mae5ge5": 19.2
          },
          "other": {
            "n": 164,
            "episodes": 34,
            "mean": 0.702,
            "es10": -5.099,
            "down2": 18.3,
            "n5": 150,
            "mean5": 1.108,
            "mae5p10": -6.749,
            "mae5ge5": 16
          },
          "strategy": {
            "cagr": 179.99,
            "mdd": -32.04,
            "cdar": -30.25,
            "top10": -8.48,
            "maxUnderwater": 118,
            "calmar": 5.618,
            "sharpe": 2.26,
            "exp": 92.93,
            "cuts": 27,
            "avoid": 22.38,
            "miss": 21.69,
            "upRetained": 92.99,
            "turn": 92.99
          },
          "fixed": {
            "cagr": 157.47,
            "mdd": -34.22,
            "cdar": -32.01,
            "top10": -9.04,
            "maxUnderwater": 118,
            "calmar": 4.602,
            "sharpe": 2.09,
            "exp": 92.93,
            "cuts": 191,
            "avoid": 13.84,
            "miss": 21.88,
            "upRetained": 92.93,
            "turn": 74.25
          }
        },
        "ret3": {
          "hit": {
            "n": 19,
            "episodes": 8,
            "mean": 1.212,
            "es10": -2.435,
            "down2": 5.3,
            "n5": 19,
            "mean5": 3.647,
            "mae5p10": -3.35,
            "mae5ge5": 5.3
          },
          "other": {
            "n": 172,
            "episodes": 36,
            "mean": 0.527,
            "es10": -5.789,
            "down2": 22.1,
            "n5": 157,
            "mean5": 0.962,
            "mae5p10": -6.921,
            "mae5ge5": 17.8
          },
          "strategy": {
            "cagr": 141.9,
            "mdd": -38.1,
            "cdar": -36,
            "top10": -9.81,
            "maxUnderwater": 118,
            "calmar": 3.724,
            "sharpe": 1.89,
            "exp": 95.03,
            "cuts": 19,
            "avoid": 4.61,
            "miss": 16.12,
            "upRetained": 94.79,
            "turn": 88.99
          },
          "fixed": {
            "cagr": 162.45,
            "mdd": -34.87,
            "cdar": -32.63,
            "top10": -9.23,
            "maxUnderwater": 118,
            "calmar": 4.658,
            "sharpe": 2.092,
            "exp": 95.03,
            "cuts": 191,
            "avoid": 9.74,
            "miss": 15.4,
            "upRetained": 95.03,
            "turn": 75.66
          }
        },
        "fit": {
          "hit": {
            "n": 28,
            "episodes": 9,
            "mean": -0.132,
            "es10": -4.655,
            "down2": 17.9,
            "n5": 28,
            "mean5": 0.951,
            "mae5p10": -5.198,
            "mae5ge5": 10.7
          },
          "other": {
            "n": 163,
            "episodes": 33,
            "mean": 0.72,
            "es10": -5.625,
            "down2": 20.9,
            "n5": 148,
            "mean5": 1.309,
            "mae5p10": -6.798,
            "mae5ge5": 17.6
          },
          "strategy": {
            "cagr": 181.62,
            "mdd": -33.19,
            "cdar": -30.76,
            "top10": -8.51,
            "maxUnderwater": 140,
            "calmar": 5.473,
            "sharpe": 2.184,
            "exp": 92.67,
            "cuts": 28,
            "avoid": 14.26,
            "miss": 12.42,
            "upRetained": 95.99,
            "turn": 83.05
          },
          "fixed": {
            "cagr": 156.85,
            "mdd": -34.13,
            "cdar": -31.93,
            "top10": -9.02,
            "maxUnderwater": 118,
            "calmar": 4.595,
            "sharpe": 2.09,
            "exp": 92.67,
            "cuts": 191,
            "avoid": 14.35,
            "miss": 22.69,
            "upRetained": 92.67,
            "turn": 74.07
          }
        }
      },
      "vol": {
        "strategy": {
          "cagr": 174.53,
          "mdd": -36.41,
          "cdar": -34.1,
          "top10": -9.68,
          "maxUnderwater": 118,
          "calmar": 4.793,
          "sharpe": 2.095,
          "exp": 100,
          "cuts": 0,
          "avoid": 0,
          "miss": 0,
          "upRetained": 100,
          "turn": 79
        },
        "fixed": {
          "cagr": 174.53,
          "mdd": -36.41,
          "cdar": -34.1,
          "top10": -9.68,
          "maxUnderwater": 118,
          "calmar": 4.793,
          "sharpe": 2.095,
          "exp": 100,
          "cuts": 0,
          "avoid": 0,
          "miss": 0,
          "upRetained": 100,
          "turn": 79
        }
      }
    },
    "all": {
      "base": {
        "cagr": 41.92,
        "mdd": -36.41,
        "cdar": -29.39,
        "top10": -23.45,
        "maxUnderwater": 507,
        "calmar": 1.151,
        "sharpe": 1.196,
        "exp": 100,
        "cuts": 0,
        "avoid": 0,
        "miss": 0,
        "upRetained": 100,
        "turn": 595
      },
      "pool": {
        "n": 2315,
        "episodes": 257,
        "mean": 0.207,
        "es10": -3.563,
        "down2": 9.5,
        "n5": 2285,
        "mean5": 0.721,
        "mae5p10": -3.979,
        "mae5ge5": 6.8
      },
      "rules": {
        "z1": {
          "hit": {
            "n": 389,
            "episodes": 139,
            "mean": 0.345,
            "es10": -2.695,
            "down2": 6.7,
            "n5": 386,
            "mean5": 0.782,
            "mae5p10": -3.049,
            "mae5ge5": 3.1
          },
          "other": {
            "n": 1926,
            "episodes": 247,
            "mean": 0.179,
            "es10": -3.722,
            "down2": 10,
            "n5": 1899,
            "mean5": 0.708,
            "mae5p10": -4.172,
            "mae5ge5": 7.5
          },
          "strategy": {
            "cagr": 33.66,
            "mdd": -33.88,
            "cdar": -28.33,
            "top10": -23.62,
            "maxUnderwater": 544,
            "calmar": 0.993,
            "sharpe": 1.045,
            "exp": 91.93,
            "cuts": 389,
            "avoid": 85.3,
            "miss": 152.39,
            "upRetained": 92.04,
            "turn": 704.15
          },
          "fixed": {
            "cagr": 38.67,
            "mdd": -33.9,
            "cdar": -27.17,
            "top10": -21.72,
            "maxUnderwater": 457,
            "calmar": 1.141,
            "sharpe": 1.198,
            "exp": 91.93,
            "cuts": 2411,
            "avoid": 115.32,
            "miss": 154.36,
            "upRetained": 91.93,
            "turn": 555.24
          }
        },
        "z2": {
          "hit": {
            "n": 76,
            "episodes": 47,
            "mean": 0.501,
            "es10": -2.424,
            "down2": 6.6,
            "n5": 76,
            "mean5": 1.263,
            "mae5p10": -3.002,
            "mae5ge5": 2.6
          },
          "other": {
            "n": 2239,
            "episodes": 256,
            "mean": 0.197,
            "es10": -3.6,
            "down2": 9.6,
            "n5": 2209,
            "mean5": 0.702,
            "mae5p10": -4.004,
            "mae5ge5": 6.9
          },
          "strategy": {
            "cagr": 39.39,
            "mdd": -36.59,
            "cdar": -29.53,
            "top10": -23.63,
            "maxUnderwater": 524,
            "calmar": 1.076,
            "sharpe": 1.148,
            "exp": 98.42,
            "cuts": 76,
            "avoid": 15.62,
            "miss": 34.66,
            "upRetained": 98.19,
            "turn": 637.01
          },
          "fixed": {
            "cagr": 41.28,
            "mdd": -35.93,
            "cdar": -28.96,
            "top10": -23.11,
            "maxUnderwater": 481,
            "calmar": 1.149,
            "sharpe": 1.196,
            "exp": 98.42,
            "cuts": 2411,
            "avoid": 22.53,
            "miss": 30.16,
            "upRetained": 98.42,
            "turn": 587.26
          }
        },
        "count2": {
          "hit": {
            "n": 294,
            "episodes": 102,
            "mean": 0.212,
            "es10": -3.204,
            "down2": 8.8,
            "n5": 290,
            "mean5": 0.717,
            "mae5p10": -3.068,
            "mae5ge5": 2.4
          },
          "other": {
            "n": 2021,
            "episodes": 248,
            "mean": 0.206,
            "es10": -3.607,
            "down2": 9.5,
            "n5": 1995,
            "mean5": 0.721,
            "mae5p10": -4.136,
            "mae5ge5": 7.4
          },
          "strategy": {
            "cagr": 38.3,
            "mdd": -34.34,
            "cdar": -29.5,
            "top10": -22.95,
            "maxUnderwater": 525,
            "calmar": 1.115,
            "sharpe": 1.145,
            "exp": 93.9,
            "cuts": 294,
            "avoid": 79.74,
            "miss": 110.89,
            "upRetained": 94.2,
            "turn": 638.46
          },
          "fixed": {
            "cagr": 39.46,
            "mdd": -34.52,
            "cdar": -27.71,
            "top10": -22.15,
            "maxUnderwater": 481,
            "calmar": 1.143,
            "sharpe": 1.197,
            "exp": 93.9,
            "cuts": 2411,
            "avoid": 87.16,
            "miss": 116.66,
            "upRetained": 93.9,
            "turn": 564.98
          }
        },
        "mean3": {
          "hit": {
            "n": 260,
            "episodes": 94,
            "mean": 0.345,
            "es10": -3.041,
            "down2": 7.7,
            "n5": 258,
            "mean5": 0.904,
            "mae5p10": -3,
            "mae5ge5": 2.7
          },
          "other": {
            "n": 2055,
            "episodes": 251,
            "mean": 0.189,
            "es10": -3.626,
            "down2": 9.7,
            "n5": 2027,
            "mean5": 0.697,
            "mae5p10": -4.135,
            "mae5ge5": 7.3
          },
          "strategy": {
            "cagr": 36.6,
            "mdd": -34.15,
            "cdar": -29.09,
            "top10": -23.34,
            "maxUnderwater": 526,
            "calmar": 1.072,
            "sharpe": 1.106,
            "exp": 94.61,
            "cuts": 260,
            "avoid": 65.59,
            "miss": 110.5,
            "upRetained": 94.23,
            "turn": 641.32
          },
          "fixed": {
            "cagr": 39.75,
            "mdd": -34.74,
            "cdar": -27.91,
            "top10": -22.27,
            "maxUnderwater": 481,
            "calmar": 1.144,
            "sharpe": 1.197,
            "exp": 94.61,
            "cuts": 2411,
            "avoid": 77.08,
            "miss": 103.17,
            "upRetained": 94.61,
            "turn": 568.46
          }
        },
        "ret2": {
          "hit": {
            "n": 134,
            "episodes": 95,
            "mean": 0.33,
            "es10": -4.342,
            "down2": 12.7,
            "n5": 133,
            "mean5": 1.502,
            "mae5p10": -4.588,
            "mae5ge5": 9
          },
          "other": {
            "n": 2181,
            "episodes": 253,
            "mean": 0.199,
            "es10": -3.504,
            "down2": 9.3,
            "n5": 2152,
            "mean5": 0.672,
            "mae5p10": -3.922,
            "mae5ge5": 6.6
          },
          "strategy": {
            "cagr": 39.01,
            "mdd": -32.66,
            "cdar": -29.18,
            "top10": -23.02,
            "maxUnderwater": 526,
            "calmar": 1.194,
            "sharpe": 1.158,
            "exp": 97.22,
            "cuts": 134,
            "avoid": 50.29,
            "miss": 72.41,
            "upRetained": 96.22,
            "turn": 683.79
          },
          "fixed": {
            "cagr": 40.8,
            "mdd": -35.55,
            "cdar": -28.63,
            "top10": -22.84,
            "maxUnderwater": 481,
            "calmar": 1.148,
            "sharpe": 1.197,
            "exp": 97.22,
            "cuts": 2411,
            "avoid": 39.73,
            "miss": 53.17,
            "upRetained": 97.22,
            "turn": 581.34
          }
        },
        "ret3": {
          "hit": {
            "n": 80,
            "episodes": 51,
            "mean": 0.776,
            "es10": -2.607,
            "down2": 8.8,
            "n5": 79,
            "mean5": 1.753,
            "mae5p10": -3.069,
            "mae5ge5": 2.5
          },
          "other": {
            "n": 2235,
            "episodes": 256,
            "mean": 0.186,
            "es10": -3.597,
            "down2": 9.5,
            "n5": 2206,
            "mean5": 0.684,
            "mae5p10": -4.022,
            "mae5ge5": 6.9
          },
          "strategy": {
            "cagr": 37.98,
            "mdd": -38.1,
            "cdar": -29.87,
            "top10": -24.19,
            "maxUnderwater": 524,
            "calmar": 0.997,
            "sharpe": 1.122,
            "exp": 98.32,
            "cuts": 81,
            "avoid": 17.01,
            "miss": 48.06,
            "upRetained": 97.49,
            "turn": 641.98
          },
          "fixed": {
            "cagr": 41.24,
            "mdd": -35.89,
            "cdar": -28.93,
            "top10": -23.09,
            "maxUnderwater": 481,
            "calmar": 1.149,
            "sharpe": 1.196,
            "exp": 98.32,
            "cuts": 2411,
            "avoid": 24.01,
            "miss": 32.14,
            "upRetained": 98.32,
            "turn": 586.75
          }
        },
        "fit": {
          "hit": {
            "n": 342,
            "episodes": 128,
            "mean": 0.185,
            "es10": -2.911,
            "down2": 8.2,
            "n5": 340,
            "mean5": 0.579,
            "mae5p10": -3.082,
            "mae5ge5": 4.4
          },
          "other": {
            "n": 1973,
            "episodes": 249,
            "mean": 0.211,
            "es10": -3.666,
            "down2": 9.7,
            "n5": 1945,
            "mean5": 0.746,
            "mae5p10": -4.112,
            "mae5ge5": 7.2
          },
          "strategy": {
            "cagr": 38.01,
            "mdd": -33.19,
            "cdar": -27.21,
            "top10": -22.64,
            "maxUnderwater": 526,
            "calmar": 1.145,
            "sharpe": 1.137,
            "exp": 92.78,
            "cuts": 348,
            "avoid": 88.4,
            "miss": 116.64,
            "upRetained": 93.9,
            "turn": 724.02
          },
          "fixed": {
            "cagr": 39.01,
            "mdd": -34.17,
            "cdar": -27.4,
            "top10": -21.9,
            "maxUnderwater": 481,
            "calmar": 1.142,
            "sharpe": 1.198,
            "exp": 92.78,
            "cuts": 2411,
            "avoid": 103.17,
            "miss": 138.09,
            "upRetained": 92.78,
            "turn": 559.44
          }
        }
      },
      "vol": {
        "strategy": {
          "cagr": 31.66,
          "mdd": -36.41,
          "cdar": -27.7,
          "top10": -19.81,
          "maxUnderwater": 336,
          "calmar": 0.87,
          "sharpe": 1.138,
          "exp": 93.28,
          "cuts": 324,
          "avoid": 159.6,
          "miss": 268.9,
          "upRetained": 85.95,
          "turn": 582.2
        },
        "fixed": {
          "cagr": 39.21,
          "mdd": -34.33,
          "cdar": -27.54,
          "top10": -22.01,
          "maxUnderwater": 481,
          "calmar": 1.142,
          "sharpe": 1.198,
          "exp": 93.28,
          "cuts": 2411,
          "avoid": 96.05,
          "miss": 128.57,
          "upRetained": 93.28,
          "turn": 561.9
        }
      }
    },
    "early": {
      "base": {
        "cagr": 24.23,
        "mdd": -22.01,
        "cdar": -19.9,
        "top10": -14.37,
        "maxUnderwater": 306,
        "calmar": 1.101,
        "sharpe": 0.971,
        "exp": 100,
        "cuts": 0,
        "avoid": 0,
        "miss": 0,
        "upRetained": 100,
        "turn": 219
      },
      "pool": {
        "n": 1059,
        "episodes": 83,
        "mean": 0.141,
        "es10": -3.011,
        "down2": 6.5,
        "n5": 1052,
        "mean5": 0.586,
        "mae5p10": -3.333,
        "mae5ge5": 5.1
      },
      "rules": {
        "z1": {
          "hit": {
            "n": 182,
            "episodes": 56,
            "mean": 0.214,
            "es10": -2.543,
            "down2": 6.6,
            "n5": 179,
            "mean5": 0.512,
            "mae5p10": -3.132,
            "mae5ge5": 3.4
          },
          "other": {
            "n": 877,
            "episodes": 83,
            "mean": 0.126,
            "es10": -3.092,
            "down2": 6.5,
            "n5": 873,
            "mean5": 0.601,
            "mae5p10": -3.404,
            "mae5ge5": 5.5
          },
          "strategy": {
            "cagr": 19.75,
            "mdd": -23.1,
            "cdar": -20.71,
            "top10": -14.26,
            "maxUnderwater": 307,
            "calmar": 0.855,
            "sharpe": 0.854,
            "exp": 91.84,
            "cuts": 182,
            "avoid": 36.02,
            "miss": 55.49,
            "upRetained": 91.77,
            "turn": 274.09
          },
          "fixed": {
            "cagr": 22.46,
            "mdd": -20.3,
            "cdar": -18.35,
            "top10": -14.19,
            "maxUnderwater": 306,
            "calmar": 1.107,
            "sharpe": 0.972,
            "exp": 91.84,
            "cuts": 1115,
            "avoid": 42.99,
            "miss": 55.01,
            "upRetained": 91.84,
            "turn": 205.77
          }
        },
        "z2": {
          "hit": {
            "n": 33,
            "episodes": 21,
            "mean": 0.421,
            "es10": -2.007,
            "down2": 6.1,
            "n5": 33,
            "mean5": 1.419,
            "mae5p10": -2.869,
            "mae5ge5": 3
          },
          "other": {
            "n": 1026,
            "episodes": 83,
            "mean": 0.132,
            "es10": -3.031,
            "down2": 6.5,
            "n5": 1019,
            "mean5": 0.559,
            "mae5p10": -3.373,
            "mae5ge5": 5.2
          },
          "strategy": {
            "cagr": 22.55,
            "mdd": -22.01,
            "cdar": -19.9,
            "top10": -14.54,
            "maxUnderwater": 215,
            "calmar": 1.025,
            "sharpe": 0.923,
            "exp": 98.52,
            "cuts": 33,
            "avoid": 5.6,
            "miss": 12.55,
            "upRetained": 98.14,
            "turn": 239.02
          },
          "fixed": {
            "cagr": 23.91,
            "mdd": -21.7,
            "cdar": -19.62,
            "top10": -14.16,
            "maxUnderwater": 306,
            "calmar": 1.102,
            "sharpe": 0.971,
            "exp": 98.52,
            "cuts": 1115,
            "avoid": 7.8,
            "miss": 9.97,
            "upRetained": 98.52,
            "turn": 216.61
          }
        },
        "count2": {
          "hit": {
            "n": 145,
            "episodes": 48,
            "mean": 0.122,
            "es10": -3.11,
            "down2": 9,
            "n5": 141,
            "mean5": 0.484,
            "mae5p10": -3.158,
            "mae5ge5": 2.1
          },
          "other": {
            "n": 914,
            "episodes": 81,
            "mean": 0.144,
            "es10": -2.967,
            "down2": 6.1,
            "n5": 911,
            "mean5": 0.601,
            "mae5p10": -3.382,
            "mae5ge5": 5.6
          },
          "strategy": {
            "cagr": 22.33,
            "mdd": -20.61,
            "cdar": -18.77,
            "top10": -14.77,
            "maxUnderwater": 306,
            "calmar": 1.084,
            "sharpe": 0.939,
            "exp": 93.5,
            "cuts": 145,
            "avoid": 36.46,
            "miss": 45.31,
            "upRetained": 93.28,
            "turn": 245.17
          },
          "fixed": {
            "cagr": 22.82,
            "mdd": -20.65,
            "cdar": -18.67,
            "top10": -14.44,
            "maxUnderwater": 306,
            "calmar": 1.105,
            "sharpe": 0.972,
            "exp": 93.5,
            "cuts": 1115,
            "avoid": 34.25,
            "miss": 43.83,
            "upRetained": 93.5,
            "turn": 208.47
          }
        },
        "mean3": {
          "hit": {
            "n": 128,
            "episodes": 45,
            "mean": 0.131,
            "es10": -3.188,
            "down2": 8.6,
            "n5": 126,
            "mean5": 0.585,
            "mae5p10": -3,
            "mae5ge5": 3.2
          },
          "other": {
            "n": 931,
            "episodes": 81,
            "mean": 0.142,
            "es10": -2.956,
            "down2": 6.2,
            "n5": 926,
            "mean5": 0.586,
            "mae5p10": -3.382,
            "mae5ge5": 5.4
          },
          "strategy": {
            "cagr": 22.44,
            "mdd": -21.49,
            "cdar": -19.32,
            "top10": -14.89,
            "maxUnderwater": 304,
            "calmar": 1.044,
            "sharpe": 0.94,
            "exp": 94.26,
            "cuts": 128,
            "avoid": 33.73,
            "miss": 42.11,
            "upRetained": 93.75,
            "turn": 243.12
          },
          "fixed": {
            "cagr": 22.99,
            "mdd": -20.81,
            "cdar": -18.81,
            "top10": -13.56,
            "maxUnderwater": 306,
            "calmar": 1.105,
            "sharpe": 0.972,
            "exp": 94.26,
            "cuts": 1115,
            "avoid": 30.24,
            "miss": 38.69,
            "upRetained": 94.26,
            "turn": 209.71
          }
        },
        "ret2": {
          "hit": {
            "n": 31,
            "episodes": 25,
            "mean": 0.322,
            "es10": -3.466,
            "down2": 6.5,
            "n5": 31,
            "mean5": 1.207,
            "mae5p10": -3.333,
            "mae5ge5": 6.5
          },
          "other": {
            "n": 1028,
            "episodes": 83,
            "mean": 0.136,
            "es10": -2.977,
            "down2": 6.5,
            "n5": 1021,
            "mean5": 0.567,
            "mae5p10": -3.333,
            "mae5ge5": 5.1
          },
          "strategy": {
            "cagr": 22.96,
            "mdd": -23.03,
            "cdar": -20.76,
            "top10": -14.28,
            "maxUnderwater": 304,
            "calmar": 0.997,
            "sharpe": 0.941,
            "exp": 98.61,
            "cuts": 31,
            "avoid": 9.57,
            "miss": 14.57,
            "upRetained": 97.84,
            "turn": 244.93
          },
          "fixed": {
            "cagr": 23.93,
            "mdd": -21.72,
            "cdar": -19.64,
            "top10": -14.17,
            "maxUnderwater": 306,
            "calmar": 1.102,
            "sharpe": 0.971,
            "exp": 98.61,
            "cuts": 1115,
            "avoid": 7.32,
            "miss": 9.37,
            "upRetained": 98.61,
            "turn": 216.76
          }
        },
        "ret3": {
          "hit": {
            "n": 23,
            "episodes": 15,
            "mean": 0.447,
            "es10": -1.927,
            "down2": 8.7,
            "n5": 22,
            "mean5": 1.155,
            "mae5p10": -1.201,
            "mae5ge5": 0
          },
          "other": {
            "n": 1036,
            "episodes": 83,
            "mean": 0.134,
            "es10": -3.025,
            "down2": 6.5,
            "n5": 1030,
            "mean5": 0.573,
            "mae5p10": -3.382,
            "mae5ge5": 5.2
          },
          "strategy": {
            "cagr": 23.01,
            "mdd": -22.01,
            "cdar": -19.91,
            "top10": -14.56,
            "maxUnderwater": 306,
            "calmar": 1.045,
            "sharpe": 0.936,
            "exp": 98.92,
            "cuts": 24,
            "avoid": 3.85,
            "miss": 8.99,
            "upRetained": 98.67,
            "turn": 232.01
          },
          "fixed": {
            "cagr": 24,
            "mdd": -21.79,
            "cdar": -19.7,
            "top10": -14.22,
            "maxUnderwater": 306,
            "calmar": 1.102,
            "sharpe": 0.971,
            "exp": 98.92,
            "cuts": 1115,
            "avoid": 5.67,
            "miss": 7.25,
            "upRetained": 98.92,
            "turn": 217.26
          }
        },
        "fit": {
          "hit": {
            "n": 158,
            "episodes": 52,
            "mean": 0.077,
            "es10": -2.784,
            "down2": 7.6,
            "n5": 156,
            "mean5": 0.548,
            "mae5p10": -3.222,
            "mae5ge5": 3.8
          },
          "other": {
            "n": 901,
            "episodes": 82,
            "mean": 0.152,
            "es10": -3.031,
            "down2": 6.3,
            "n5": 896,
            "mean5": 0.592,
            "mae5p10": -3.376,
            "mae5ge5": 5.4
          },
          "strategy": {
            "cagr": 23.14,
            "mdd": -22.53,
            "cdar": -19.92,
            "top10": -13.66,
            "maxUnderwater": 356,
            "calmar": 1.027,
            "sharpe": 0.967,
            "exp": 92.69,
            "cuts": 163,
            "avoid": 40.98,
            "miss": 43.77,
            "upRetained": 93.51,
            "turn": 284.04
          },
          "fixed": {
            "cagr": 22.65,
            "mdd": -20.48,
            "cdar": -18.51,
            "top10": -14.32,
            "maxUnderwater": 306,
            "calmar": 1.106,
            "sharpe": 0.972,
            "exp": 92.69,
            "cuts": 1115,
            "avoid": 38.51,
            "miss": 49.27,
            "upRetained": 92.69,
            "turn": 207.16
          }
        }
      },
      "vol": {
        "strategy": {
          "cagr": 23.24,
          "mdd": -21.43,
          "cdar": -14.78,
          "top10": -12.72,
          "maxUnderwater": 306,
          "calmar": 1.084,
          "sharpe": 1.048,
          "exp": 92.65,
          "cuts": 164,
          "avoid": 66.87,
          "miss": 76.62,
          "upRetained": 88.63,
          "turn": 216.43
        },
        "fixed": {
          "cagr": 22.64,
          "mdd": -20.47,
          "cdar": -18.5,
          "top10": -14.31,
          "maxUnderwater": 306,
          "calmar": 1.106,
          "sharpe": 0.972,
          "exp": 92.65,
          "cuts": 1115,
          "avoid": 38.74,
          "miss": 49.57,
          "upRetained": 92.65,
          "turn": 207.09
        }
      }
    },
    "late": {
      "base": {
        "cagr": 46.67,
        "mdd": -30.88,
        "cdar": -28.93,
        "top10": -17.32,
        "maxUnderwater": 507,
        "calmar": 1.511,
        "sharpe": 1.213,
        "exp": 100,
        "cuts": 0,
        "avoid": 0,
        "miss": 0,
        "upRetained": 100,
        "turn": 299
      },
      "pool": {
        "n": 1065,
        "episodes": 140,
        "mean": 0.202,
        "es10": -3.599,
        "down2": 10.4,
        "n5": 1057,
        "mean5": 0.767,
        "mae5p10": -4.135,
        "mae5ge5": 6.8
      },
      "rules": {
        "z1": {
          "hit": {
            "n": 172,
            "episodes": 71,
            "mean": 0.527,
            "es10": -2.336,
            "down2": 5.8,
            "n5": 172,
            "mean5": 0.914,
            "mae5p10": -2.938,
            "mae5ge5": 2.3
          },
          "other": {
            "n": 893,
            "episodes": 135,
            "mean": 0.14,
            "es10": -3.786,
            "down2": 11.3,
            "n5": 885,
            "mean5": 0.738,
            "mae5p10": -4.243,
            "mae5ge5": 7.7
          },
          "strategy": {
            "cagr": 33.26,
            "mdd": -30.7,
            "cdar": -28.45,
            "top10": -17.3,
            "maxUnderwater": 544,
            "calmar": 1.083,
            "sharpe": 0.976,
            "exp": 92.22,
            "cuts": 172,
            "avoid": 33.89,
            "miss": 79.18,
            "upRetained": 91.48,
            "turn": 352.97
          },
          "fixed": {
            "cagr": 43.27,
            "mdd": -28.49,
            "cdar": -26.73,
            "top10": -16.1,
            "maxUnderwater": 481,
            "calmar": 1.519,
            "sharpe": 1.218,
            "exp": 92.22,
            "cuts": 1105,
            "avoid": 55.02,
            "miss": 72.37,
            "upRetained": 92.22,
            "turn": 278.33
          }
        },
        "z2": {
          "hit": {
            "n": 33,
            "episodes": 20,
            "mean": 0.722,
            "es10": -2.697,
            "down2": 9.1,
            "n5": 33,
            "mean5": 1.14,
            "mae5p10": -2.92,
            "mae5ge5": 3
          },
          "other": {
            "n": 1032,
            "episodes": 140,
            "mean": 0.186,
            "es10": -3.613,
            "down2": 10.5,
            "n5": 1024,
            "mean5": 0.755,
            "mae5p10": -4.158,
            "mae5ge5": 6.9
          },
          "strategy": {
            "cagr": 42.91,
            "mdd": -30.88,
            "cdar": -28.93,
            "top10": -17.22,
            "maxUnderwater": 524,
            "calmar": 1.39,
            "sharpe": 1.148,
            "exp": 98.51,
            "cuts": 33,
            "avoid": 6.85,
            "miss": 18.77,
            "upRetained": 97.98,
            "turn": 316.99
          },
          "fixed": {
            "cagr": 46.02,
            "mdd": -30.42,
            "cdar": -28.51,
            "top10": -17.15,
            "maxUnderwater": 481,
            "calmar": 1.512,
            "sharpe": 1.214,
            "exp": 98.51,
            "cuts": 1105,
            "avoid": 10.56,
            "miss": 13.88,
            "upRetained": 98.51,
            "turn": 295.05
          }
        },
        "count2": {
          "hit": {
            "n": 121,
            "episodes": 46,
            "mean": 0.267,
            "es10": -2.892,
            "down2": 9.1,
            "n5": 121,
            "mean5": 0.639,
            "mae5p10": -2.941,
            "mae5ge5": 2.5
          },
          "other": {
            "n": 944,
            "episodes": 135,
            "mean": 0.194,
            "es10": -3.672,
            "down2": 10.6,
            "n5": 936,
            "mean5": 0.784,
            "mae5p10": -4.203,
            "mae5ge5": 7.4
          },
          "strategy": {
            "cagr": 42.04,
            "mdd": -32.78,
            "cdar": -30.35,
            "top10": -17.23,
            "maxUnderwater": 525,
            "calmar": 1.283,
            "sharpe": 1.147,
            "exp": 94.52,
            "cuts": 121,
            "avoid": 31.8,
            "miss": 47.94,
            "upRetained": 94.84,
            "turn": 316.21
          },
          "fixed": {
            "cagr": 44.28,
            "mdd": -29.2,
            "cdar": -27.39,
            "top10": -16.49,
            "maxUnderwater": 481,
            "calmar": 1.516,
            "sharpe": 1.216,
            "exp": 94.52,
            "cuts": 1105,
            "avoid": 38.71,
            "miss": 50.91,
            "upRetained": 94.52,
            "turn": 284.47
          }
        },
        "mean3": {
          "hit": {
            "n": 102,
            "episodes": 40,
            "mean": 0.554,
            "es10": -2.245,
            "down2": 6.9,
            "n5": 102,
            "mean5": 0.808,
            "mae5p10": -2.868,
            "mae5ge5": 2
          },
          "other": {
            "n": 963,
            "episodes": 138,
            "mean": 0.165,
            "es10": -3.712,
            "down2": 10.8,
            "n5": 955,
            "mean5": 0.763,
            "mae5p10": -4.222,
            "mae5ge5": 7.3
          },
          "strategy": {
            "cagr": 38.38,
            "mdd": -31.76,
            "cdar": -29.37,
            "top10": -17.46,
            "maxUnderwater": 526,
            "calmar": 1.209,
            "sharpe": 1.072,
            "exp": 95.38,
            "cuts": 102,
            "avoid": 20.06,
            "miss": 48.33,
            "upRetained": 94.8,
            "turn": 320.13
          },
          "fixed": {
            "cagr": 44.66,
            "mdd": -29.47,
            "cdar": -27.63,
            "top10": -16.63,
            "maxUnderwater": 481,
            "calmar": 1.515,
            "sharpe": 1.216,
            "exp": 95.38,
            "cuts": 1105,
            "avoid": 32.63,
            "miss": 42.92,
            "upRetained": 95.38,
            "turn": 286.76
          }
        },
        "ret2": {
          "hit": {
            "n": 76,
            "episodes": 53,
            "mean": 0.469,
            "es10": -2.739,
            "down2": 7.9,
            "n5": 76,
            "mean5": 1.424,
            "mae5p10": -3.4,
            "mae5ge5": 6.6
          },
          "other": {
            "n": 989,
            "episodes": 138,
            "mean": 0.182,
            "es10": -3.658,
            "down2": 10.6,
            "n5": 981,
            "mean5": 0.716,
            "mae5p10": -4.167,
            "mae5ge5": 6.8
          },
          "strategy": {
            "cagr": 40.81,
            "mdd": -32.66,
            "cdar": -30.61,
            "top10": -17.48,
            "maxUnderwater": 526,
            "calmar": 1.249,
            "sharpe": 1.115,
            "exp": 96.56,
            "cuts": 76,
            "avoid": 18.34,
            "miss": 36.15,
            "upRetained": 96.11,
            "turn": 347.87
          },
          "fixed": {
            "cagr": 45.17,
            "mdd": -29.83,
            "cdar": -27.97,
            "top10": -16.83,
            "maxUnderwater": 481,
            "calmar": 1.514,
            "sharpe": 1.215,
            "exp": 96.56,
            "cuts": 1105,
            "avoid": 24.31,
            "miss": 31.98,
            "upRetained": 96.56,
            "turn": 289.88
          }
        },
        "ret3": {
          "hit": {
            "n": 38,
            "episodes": 28,
            "mean": 0.757,
            "es10": -2.852,
            "down2": 10.5,
            "n5": 38,
            "mean5": 1.153,
            "mae5p10": -3.111,
            "mae5ge5": 2.6
          },
          "other": {
            "n": 1027,
            "episodes": 139,
            "mean": 0.182,
            "es10": -3.628,
            "down2": 10.4,
            "n5": 1019,
            "mean5": 0.753,
            "mae5p10": -4.167,
            "mae5ge5": 7
          },
          "strategy": {
            "cagr": 42.17,
            "mdd": -30.9,
            "cdar": -28.82,
            "top10": -16.98,
            "maxUnderwater": 524,
            "calmar": 1.365,
            "sharpe": 1.139,
            "exp": 98.28,
            "cuts": 38,
            "avoid": 8.56,
            "miss": 22.95,
            "upRetained": 97.53,
            "turn": 322.98
          },
          "fixed": {
            "cagr": 45.92,
            "mdd": -30.36,
            "cdar": -28.45,
            "top10": -17.11,
            "maxUnderwater": 481,
            "calmar": 1.513,
            "sharpe": 1.214,
            "exp": 98.28,
            "cuts": 1105,
            "avoid": 12.16,
            "miss": 15.99,
            "upRetained": 98.28,
            "turn": 294.45
          }
        },
        "fit": {
          "hit": {
            "n": 156,
            "episodes": 67,
            "mean": 0.35,
            "es10": -2.621,
            "down2": 7.1,
            "n5": 156,
            "mean5": 0.543,
            "mae5p10": -2.913,
            "mae5ge5": 3.8
          },
          "other": {
            "n": 909,
            "episodes": 136,
            "mean": 0.177,
            "es10": -3.747,
            "down2": 11,
            "n5": 901,
            "mean5": 0.806,
            "mae5p10": -4.225,
            "mae5ge5": 7.3
          },
          "strategy": {
            "cagr": 38.03,
            "mdd": -28.82,
            "cdar": -26.7,
            "top10": -17.62,
            "maxUnderwater": 526,
            "calmar": 1.319,
            "sharpe": 1.066,
            "exp": 92.9,
            "cuts": 157,
            "avoid": 33.15,
            "miss": 60.45,
            "upRetained": 93.5,
            "turn": 358.93
          },
          "fixed": {
            "cagr": 43.57,
            "mdd": -28.7,
            "cdar": -26.93,
            "top10": -16.21,
            "maxUnderwater": 481,
            "calmar": 1.518,
            "sharpe": 1.217,
            "exp": 92.9,
            "cuts": 1105,
            "avoid": 50.22,
            "miss": 66.06,
            "upRetained": 92.9,
            "turn": 280.14
          }
        }
      },
      "vol": {
        "strategy": {
          "cagr": 36.69,
          "mdd": -27.17,
          "cdar": -25.12,
          "top10": -15.28,
          "maxUnderwater": 336,
          "calmar": 1.35,
          "sharpe": 1.231,
          "exp": 94.07,
          "cuts": 131,
          "avoid": 78.46,
          "miss": 125.45,
          "upRetained": 86.51,
          "turn": 294.41
        },
        "fixed": {
          "cagr": 44.08,
          "mdd": -29.07,
          "cdar": -27.26,
          "top10": -16.41,
          "maxUnderwater": 481,
          "calmar": 1.517,
          "sharpe": 1.216,
          "exp": 94.07,
          "cuts": 1105,
          "avoid": 41.9,
          "miss": 55.12,
          "upRetained": 94.07,
          "turn": 283.27
        }
      }
    }
  },
  "ci": {
    "z1": [
      -6.513,
      -0.12
    ],
    "z2": [
      -9.631,
      5.307
    ],
    "count2": [
      -4.195,
      2.8
    ],
    "mean3": [
      -6.037,
      2.518
    ],
    "ret2": [
      -4.464,
      11.448
    ],
    "ret3": [
      -8.473,
      9.553
    ],
    "fit": [
      -4.76,
      1.698
    ]
  }
}
```
