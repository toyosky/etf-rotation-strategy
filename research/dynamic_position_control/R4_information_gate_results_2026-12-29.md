# R4 历史信息增量首轮审计

依据 R4_information_gate_protocol_2026-12-29.md；使用原W/Q归档预测与实际Q10目标相同的非Void日期；不是DPC全样本复现。基础和E/R特征从Supabase日线重算，E趋势年龄、Q10持仓年龄、残差、涨速及beta分位；R单步误差、多周期差、CUSUM、PH、BOCPD。固定岭逻辑回归，扩展年度预测，训练截至上年12月15日，测试2023–26。标签为原预测CSV的loss>=5%、ret<=-2%、mfe>=5%，非DPC统一开盘标签。固定梯度400步、步长0.2，标准化±5，L2=.01。不搜索参数。没有P-All原预测、未含Void、未评估非线性模型/外部信息，不是信息论无信息证明。门槛为相对M2合并Brier/Logloss均改善且至少3年两指标同时改善；仅为初步筛查，不做交易结论。

```json
{
  "source": {
    "qSha": "3a93afe73e85448650ce0cd9f8c20ebe4b2bf304",
    "pathSha": "3839a392aa9a82588e376bd6140d0d20998e2652",
    "qRows": 1419,
    "pathRows": 1419,
    "matched": 960,
    "complete": 935,
    "counts": {
      "2021": 118,
      "2022": 132,
      "2023": 148,
      "2024": 188,
      "2025": 208,
      "2026": 141
    }
  },
  "results": {
    "loss5": {
      "periods": {
        "2023": {
          "train": 248,
          "models": {
            "M0": {
              "n": 148,
              "events": 3,
              "brier": 0.045839,
              "logloss": 0.230761,
              "auc": 0.5
            },
            "M1": {
              "n": 148,
              "events": 3,
              "brier": 0.024741,
              "logloss": 0.132688,
              "auc": 0.7655
            },
            "M2": {
              "n": 148,
              "events": 3,
              "brier": 0.023866,
              "logloss": 0.121626,
              "auc": 0.7954
            },
            "M2E": {
              "n": 148,
              "events": 3,
              "brier": 0.029587,
              "logloss": 0.144109,
              "auc": 0.6943
            },
            "M2R": {
              "n": 148,
              "events": 3,
              "brier": 0.02459,
              "logloss": 0.1227,
              "auc": 0.8046
            },
            "M2ER": {
              "n": 148,
              "events": 3,
              "brier": 0.0298,
              "logloss": 0.142996,
              "auc": 0.7862
            },
            "M1E": {
              "n": 148,
              "events": 3,
              "brier": 0.032917,
              "logloss": 0.159319,
              "auc": 0.6483
            },
            "M1R": {
              "n": 148,
              "events": 3,
              "brier": 0.024994,
              "logloss": 0.129686,
              "auc": 0.8483
            },
            "M1ER": {
              "n": 148,
              "events": 3,
              "brier": 0.031965,
              "logloss": 0.152443,
              "auc": 0.8046
            }
          }
        },
        "2024": {
          "train": 391,
          "models": {
            "M0": {
              "n": 188,
              "events": 35,
              "brier": 0.155531,
              "logloss": 0.497086,
              "auc": 0.5
            },
            "M1": {
              "n": 188,
              "events": 35,
              "brier": 0.156605,
              "logloss": 0.52999,
              "auc": 0.6812
            },
            "M2": {
              "n": 188,
              "events": 35,
              "brier": 0.17058,
              "logloss": 0.578102,
              "auc": 0.6581
            },
            "M2E": {
              "n": 188,
              "events": 35,
              "brier": 0.155793,
              "logloss": 0.525507,
              "auc": 0.6719
            },
            "M2R": {
              "n": 188,
              "events": 35,
              "brier": 0.167832,
              "logloss": 0.592785,
              "auc": 0.6517
            },
            "M2ER": {
              "n": 188,
              "events": 35,
              "brier": 0.157757,
              "logloss": 0.543222,
              "auc": 0.6644
            },
            "M1E": {
              "n": 188,
              "events": 35,
              "brier": 0.143547,
              "logloss": 0.483284,
              "auc": 0.7044
            },
            "M1R": {
              "n": 188,
              "events": 35,
              "brier": 0.16028,
              "logloss": 0.568071,
              "auc": 0.659
            },
            "M1ER": {
              "n": 188,
              "events": 35,
              "brier": 0.150037,
              "logloss": 0.516677,
              "auc": 0.6835
            }
          }
        },
        "2025": {
          "train": 576,
          "models": {
            "M0": {
              "n": 208,
              "events": 28,
              "brier": 0.116501,
              "logloss": 0.395094,
              "auc": 0.5
            },
            "M1": {
              "n": 208,
              "events": 28,
              "brier": 0.095001,
              "logloss": 0.323457,
              "auc": 0.823
            },
            "M2": {
              "n": 208,
              "events": 28,
              "brier": 0.092034,
              "logloss": 0.31428,
              "auc": 0.8141
            },
            "M2E": {
              "n": 208,
              "events": 28,
              "brier": 0.098148,
              "logloss": 0.330593,
              "auc": 0.8442
            },
            "M2R": {
              "n": 208,
              "events": 28,
              "brier": 0.091923,
              "logloss": 0.312714,
              "auc": 0.8278
            },
            "M2ER": {
              "n": 208,
              "events": 28,
              "brier": 0.095877,
              "logloss": 0.324337,
              "auc": 0.8458
            },
            "M1E": {
              "n": 208,
              "events": 28,
              "brier": 0.102205,
              "logloss": 0.344686,
              "auc": 0.8464
            },
            "M1R": {
              "n": 208,
              "events": 28,
              "brier": 0.094861,
              "logloss": 0.322595,
              "auc": 0.8335
            },
            "M1ER": {
              "n": 208,
              "events": 28,
              "brier": 0.100033,
              "logloss": 0.338085,
              "auc": 0.8476
            }
          }
        },
        "2026": {
          "train": 782,
          "models": {
            "M0": {
              "n": 141,
              "events": 42,
              "brier": 0.235079,
              "logloss": 0.695788,
              "auc": 0.5
            },
            "M1": {
              "n": 141,
              "events": 42,
              "brier": 0.182398,
              "logloss": 0.57777,
              "auc": 0.7823
            },
            "M2": {
              "n": 141,
              "events": 42,
              "brier": 0.176043,
              "logloss": 0.54043,
              "auc": 0.7944
            },
            "M2E": {
              "n": 141,
              "events": 42,
              "brier": 0.174461,
              "logloss": 0.52848,
              "auc": 0.8432
            },
            "M2R": {
              "n": 141,
              "events": 42,
              "brier": 0.175314,
              "logloss": 0.548235,
              "auc": 0.7992
            },
            "M2ER": {
              "n": 141,
              "events": 42,
              "brier": 0.172219,
              "logloss": 0.532659,
              "auc": 0.8348
            },
            "M1E": {
              "n": 141,
              "events": 42,
              "brier": 0.181102,
              "logloss": 0.565654,
              "auc": 0.83
            },
            "M1R": {
              "n": 141,
              "events": 42,
              "brier": 0.183724,
              "logloss": 0.587864,
              "auc": 0.7802
            },
            "M1ER": {
              "n": 141,
              "events": 42,
              "brier": 0.180946,
              "logloss": 0.56943,
              "auc": 0.817
            }
          }
        }
      },
      "total": {
        "M0": {
          "n": 685,
          "events": 108,
          "brier": 0.136354,
          "logloss": 0.449475,
          "auc": 0.3574
        },
        "M1": {
          "n": 685,
          "events": 108,
          "brier": 0.114718,
          "logloss": 0.391271,
          "auc": 0.7741
        },
        "M2": {
          "n": 685,
          "events": 108,
          "brier": 0.116155,
          "logloss": 0.391613,
          "auc": 0.7658
        },
        "M2E": {
          "n": 685,
          "events": 108,
          "brier": 0.114864,
          "logloss": 0.384529,
          "auc": 0.7746
        },
        "M2R": {
          "n": 685,
          "events": 108,
          "brier": 0.115374,
          "logloss": 0.397006,
          "auc": 0.7685
        },
        "M2ER": {
          "n": 685,
          "events": 108,
          "brier": 0.114298,
          "logloss": 0.388111,
          "auc": 0.7714
        },
        "M1E": {
          "n": 685,
          "events": 108,
          "brier": 0.114821,
          "logloss": 0.388158,
          "auc": 0.7863
        },
        "M1R": {
          "n": 685,
          "events": 108,
          "brier": 0.116012,
          "logloss": 0.40289,
          "auc": 0.7732
        },
        "M1ER": {
          "n": 685,
          "events": 108,
          "brier": 0.115705,
          "logloss": 0.39461,
          "auc": 0.7791
        }
      }
    },
    "nextLoss2": {
      "periods": {
        "2023": {
          "train": 248,
          "models": {
            "M0": {
              "n": 148,
              "events": 11,
              "brier": 0.069731,
              "logloss": 0.270146,
              "auc": 0.5
            },
            "M1": {
              "n": 148,
              "events": 11,
              "brier": 0.070142,
              "logloss": 0.279537,
              "auc": 0.4088
            },
            "M2": {
              "n": 148,
              "events": 11,
              "brier": 0.070835,
              "logloss": 0.28206,
              "auc": 0.4897
            },
            "M2E": {
              "n": 148,
              "events": 11,
              "brier": 0.071205,
              "logloss": 0.276912,
              "auc": 0.5401
            },
            "M2R": {
              "n": 148,
              "events": 11,
              "brier": 0.071389,
              "logloss": 0.289432,
              "auc": 0.4187
            },
            "M2ER": {
              "n": 148,
              "events": 11,
              "brier": 0.071846,
              "logloss": 0.281896,
              "auc": 0.4957
            },
            "M1E": {
              "n": 148,
              "events": 11,
              "brier": 0.070213,
              "logloss": 0.275262,
              "auc": 0.4997
            },
            "M1R": {
              "n": 148,
              "events": 11,
              "brier": 0.071499,
              "logloss": 0.288803,
              "auc": 0.3643
            },
            "M1ER": {
              "n": 148,
              "events": 11,
              "brier": 0.072147,
              "logloss": 0.283261,
              "auc": 0.4579
            }
          }
        },
        "2024": {
          "train": 391,
          "models": {
            "M0": {
              "n": 188,
              "events": 31,
              "brier": 0.142288,
              "logloss": 0.469768,
              "auc": 0.5
            },
            "M1": {
              "n": 188,
              "events": 31,
              "brier": 0.135662,
              "logloss": 0.439146,
              "auc": 0.6824
            },
            "M2": {
              "n": 188,
              "events": 31,
              "brier": 0.140019,
              "logloss": 0.451476,
              "auc": 0.6778
            },
            "M2E": {
              "n": 188,
              "events": 31,
              "brier": 0.146994,
              "logloss": 0.483891,
              "auc": 0.615
            },
            "M2R": {
              "n": 188,
              "events": 31,
              "brier": 0.141911,
              "logloss": 0.454396,
              "auc": 0.6647
            },
            "M2ER": {
              "n": 188,
              "events": 31,
              "brier": 0.152872,
              "logloss": 0.495646,
              "auc": 0.6072
            },
            "M1E": {
              "n": 188,
              "events": 31,
              "brier": 0.141082,
              "logloss": 0.465322,
              "auc": 0.6219
            },
            "M1R": {
              "n": 188,
              "events": 31,
              "brier": 0.138252,
              "logloss": 0.444515,
              "auc": 0.6706
            },
            "M1ER": {
              "n": 188,
              "events": 31,
              "brier": 0.146725,
              "logloss": 0.478828,
              "auc": 0.6067
            }
          }
        },
        "2025": {
          "train": 576,
          "models": {
            "M0": {
              "n": 208,
              "events": 20,
              "brier": 0.087248,
              "logloss": 0.318308,
              "auc": 0.5
            },
            "M1": {
              "n": 208,
              "events": 20,
              "brier": 0.09283,
              "logloss": 0.323879,
              "auc": 0.6282
            },
            "M2": {
              "n": 208,
              "events": 20,
              "brier": 0.095089,
              "logloss": 0.330394,
              "auc": 0.6202
            },
            "M2E": {
              "n": 208,
              "events": 20,
              "brier": 0.098482,
              "logloss": 0.342015,
              "auc": 0.6104
            },
            "M2R": {
              "n": 208,
              "events": 20,
              "brier": 0.106453,
              "logloss": 0.355866,
              "auc": 0.6468
            },
            "M2ER": {
              "n": 208,
              "events": 20,
              "brier": 0.108548,
              "logloss": 0.365434,
              "auc": 0.6327
            },
            "M1E": {
              "n": 208,
              "events": 20,
              "brier": 0.095763,
              "logloss": 0.334017,
              "auc": 0.6098
            },
            "M1R": {
              "n": 208,
              "events": 20,
              "brier": 0.104743,
              "logloss": 0.350843,
              "auc": 0.6484
            },
            "M1ER": {
              "n": 208,
              "events": 20,
              "brier": 0.106437,
              "logloss": 0.358516,
              "auc": 0.6338
            }
          }
        },
        "2026": {
          "train": 782,
          "models": {
            "M0": {
              "n": 141,
              "events": 35,
              "brier": 0.205372,
              "logloss": 0.633759,
              "auc": 0.5
            },
            "M1": {
              "n": 141,
              "events": 35,
              "brier": 0.224989,
              "logloss": 0.662958,
              "auc": 0.5547
            },
            "M2": {
              "n": 141,
              "events": 35,
              "brier": 0.220834,
              "logloss": 0.651279,
              "auc": 0.5655
            },
            "M2E": {
              "n": 141,
              "events": 35,
              "brier": 0.22141,
              "logloss": 0.652847,
              "auc": 0.5741
            },
            "M2R": {
              "n": 141,
              "events": 35,
              "brier": 0.212889,
              "logloss": 0.633096,
              "auc": 0.5978
            },
            "M2ER": {
              "n": 141,
              "events": 35,
              "brier": 0.213276,
              "logloss": 0.634584,
              "auc": 0.5973
            },
            "M1E": {
              "n": 141,
              "events": 35,
              "brier": 0.223297,
              "logloss": 0.659772,
              "auc": 0.5596
            },
            "M1R": {
              "n": 141,
              "events": 35,
              "brier": 0.219527,
              "logloss": 0.650809,
              "auc": 0.5782
            },
            "M1ER": {
              "n": 141,
              "events": 35,
              "brier": 0.218357,
              "logloss": 0.648074,
              "auc": 0.5787
            }
          }
        }
      },
      "total": {
        "M0": {
          "n": 685,
          "events": 97,
          "brier": 0.122884,
          "logloss": 0.414403,
          "auc": 0.4723
        },
        "M1": {
          "n": 685,
          "events": 97,
          "brier": 0.126887,
          "logloss": 0.41573,
          "auc": 0.6492
        },
        "M2": {
          "n": 685,
          "events": 97,
          "brier": 0.128063,
          "logloss": 0.419233,
          "auc": 0.6504
        },
        "M2E": {
          "n": 685,
          "events": 97,
          "brier": 0.131206,
          "logloss": 0.430868,
          "auc": 0.6239
        },
        "M2R": {
          "n": 685,
          "events": 97,
          "brier": 0.130517,
          "logloss": 0.425619,
          "auc": 0.6536
        },
        "M2ER": {
          "n": 685,
          "events": 97,
          "brier": 0.13434,
          "logloss": 0.438524,
          "auc": 0.6282
        },
        "M1E": {
          "n": 685,
          "events": 97,
          "brier": 0.128932,
          "logloss": 0.424413,
          "auc": 0.6216
        },
        "M1R": {
          "n": 685,
          "events": 97,
          "brier": 0.130384,
          "logloss": 0.424892,
          "auc": 0.6489
        },
        "M1ER": {
          "n": 685,
          "events": 97,
          "brier": 0.133123,
          "logloss": 0.434879,
          "auc": 0.6236
        }
      }
    },
    "mfe5": {
      "periods": {
        "2023": {
          "train": 248,
          "models": {
            "M0": {
              "n": 148,
              "events": 13,
              "brier": 0.109099,
              "logloss": 0.391254,
              "auc": 0.5
            },
            "M1": {
              "n": 148,
              "events": 13,
              "brier": 0.083895,
              "logloss": 0.312316,
              "auc": 0.5026
            },
            "M2": {
              "n": 148,
              "events": 13,
              "brier": 0.085045,
              "logloss": 0.318056,
              "auc": 0.4604
            },
            "M2E": {
              "n": 148,
              "events": 13,
              "brier": 0.086227,
              "logloss": 0.324634,
              "auc": 0.4826
            },
            "M2R": {
              "n": 148,
              "events": 13,
              "brier": 0.086565,
              "logloss": 0.322189,
              "auc": 0.4621
            },
            "M2ER": {
              "n": 148,
              "events": 13,
              "brier": 0.086325,
              "logloss": 0.321852,
              "auc": 0.4969
            },
            "M1E": {
              "n": 148,
              "events": 13,
              "brier": 0.085396,
              "logloss": 0.320907,
              "auc": 0.4969
            },
            "M1R": {
              "n": 148,
              "events": 13,
              "brier": 0.085516,
              "logloss": 0.31909,
              "auc": 0.4718
            },
            "M1ER": {
              "n": 148,
              "events": 13,
              "brier": 0.085548,
              "logloss": 0.321196,
              "auc": 0.4963
            }
          }
        },
        "2024": {
          "train": 391,
          "models": {
            "M0": {
              "n": 188,
              "events": 52,
              "brier": 0.206437,
              "logloss": 0.608094,
              "auc": 0.5
            },
            "M1": {
              "n": 188,
              "events": 52,
              "brier": 0.274526,
              "logloss": 0.825058,
              "auc": 0.5516
            },
            "M2": {
              "n": 188,
              "events": 52,
              "brier": 0.264639,
              "logloss": 0.786801,
              "auc": 0.5537
            },
            "M2E": {
              "n": 188,
              "events": 52,
              "brier": 0.274598,
              "logloss": 0.835926,
              "auc": 0.5564
            },
            "M2R": {
              "n": 188,
              "events": 52,
              "brier": 0.262948,
              "logloss": 0.780657,
              "auc": 0.5683
            },
            "M2ER": {
              "n": 188,
              "events": 52,
              "brier": 0.276678,
              "logloss": 0.838004,
              "auc": 0.5628
            },
            "M1E": {
              "n": 188,
              "events": 52,
              "brier": 0.282439,
              "logloss": 0.8778,
              "auc": 0.5484
            },
            "M1R": {
              "n": 188,
              "events": 52,
              "brier": 0.275248,
              "logloss": 0.824503,
              "auc": 0.5628
            },
            "M1ER": {
              "n": 188,
              "events": 52,
              "brier": 0.284711,
              "logloss": 0.88438,
              "auc": 0.5553
            }
          }
        },
        "2025": {
          "train": 576,
          "models": {
            "M0": {
              "n": 208,
              "events": 58,
              "brier": 0.204497,
              "logloss": 0.601222,
              "auc": 0.5
            },
            "M1": {
              "n": 208,
              "events": 58,
              "brier": 0.169081,
              "logloss": 0.515657,
              "auc": 0.7409
            },
            "M2": {
              "n": 208,
              "events": 58,
              "brier": 0.168632,
              "logloss": 0.510857,
              "auc": 0.7714
            },
            "M2E": {
              "n": 208,
              "events": 58,
              "brier": 0.166888,
              "logloss": 0.510216,
              "auc": 0.7551
            },
            "M2R": {
              "n": 208,
              "events": 58,
              "brier": 0.177501,
              "logloss": 0.534581,
              "auc": 0.7409
            },
            "M2ER": {
              "n": 208,
              "events": 58,
              "brier": 0.173487,
              "logloss": 0.529464,
              "auc": 0.7309
            },
            "M1E": {
              "n": 208,
              "events": 58,
              "brier": 0.169571,
              "logloss": 0.519305,
              "auc": 0.7245
            },
            "M1R": {
              "n": 208,
              "events": 58,
              "brier": 0.174581,
              "logloss": 0.531802,
              "auc": 0.7125
            },
            "M1ER": {
              "n": 208,
              "events": 58,
              "brier": 0.173212,
              "logloss": 0.531624,
              "auc": 0.7077
            }
          }
        },
        "2026": {
          "train": 782,
          "models": {
            "M0": {
              "n": 141,
              "events": 58,
              "brier": 0.274043,
              "logloss": 0.755631,
              "auc": 0.5
            },
            "M1": {
              "n": 141,
              "events": 58,
              "brier": 0.18981,
              "logloss": 0.559647,
              "auc": 0.77
            },
            "M2": {
              "n": 141,
              "events": 58,
              "brier": 0.192831,
              "logloss": 0.572532,
              "auc": 0.7671
            },
            "M2E": {
              "n": 141,
              "events": 58,
              "brier": 0.188964,
              "logloss": 0.561596,
              "auc": 0.7842
            },
            "M2R": {
              "n": 141,
              "events": 58,
              "brier": 0.194826,
              "logloss": 0.578513,
              "auc": 0.7528
            },
            "M2ER": {
              "n": 141,
              "events": 58,
              "brier": 0.189307,
              "logloss": 0.565003,
              "auc": 0.7725
            },
            "M1E": {
              "n": 141,
              "events": 58,
              "brier": 0.188239,
              "logloss": 0.553564,
              "auc": 0.7852
            },
            "M1R": {
              "n": 141,
              "events": 58,
              "brier": 0.18936,
              "logloss": 0.556895,
              "auc": 0.775
            },
            "M1ER": {
              "n": 141,
              "events": 58,
              "brier": 0.187348,
              "logloss": 0.551178,
              "auc": 0.7873
            }
          }
        }
      },
      "total": {
        "M0": {
          "n": 685,
          "events": 181,
          "brier": 0.198733,
          "logloss": 0.589526,
          "auc": 0.4433
        },
        "M1": {
          "n": 685,
          "events": 181,
          "brier": 0.183882,
          "logloss": 0.565694,
          "auc": 0.7014
        },
        "M2": {
          "n": 685,
          "events": 181,
          "brier": 0.181903,
          "logloss": 0.55763,
          "auc": 0.6972
        },
        "M2E": {
          "n": 685,
          "events": 181,
          "brier": 0.183566,
          "logloss": 0.570087,
          "auc": 0.7021
        },
        "M2R": {
          "n": 685,
          "events": 181,
          "brier": 0.184871,
          "logloss": 0.565271,
          "auc": 0.6868
        },
        "M2ER": {
          "n": 685,
          "events": 181,
          "brier": 0.186232,
          "logloss": 0.576603,
          "auc": 0.6932
        },
        "M1E": {
          "n": 685,
          "events": 181,
          "brier": 0.186204,
          "logloss": 0.581881,
          "auc": 0.7006
        },
        "M1R": {
          "n": 685,
          "events": 181,
          "brier": 0.186008,
          "logloss": 0.571341,
          "auc": 0.6939
        },
        "M1ER": {
          "n": 685,
          "events": 181,
          "brier": 0.187783,
          "logloss": 0.586999,
          "auc": 0.6963
        }
      }
    }
  },
  "gate": {
    "loss5": {
      "M2E": {
        "wins": 2,
        "pass": false
      },
      "M2R": {
        "wins": 1,
        "pass": false
      },
      "M2ER": {
        "wins": 2,
        "pass": false
      }
    },
    "nextLoss2": {
      "M2E": {
        "wins": 0,
        "pass": false
      },
      "M2R": {
        "wins": 1,
        "pass": false
      },
      "M2ER": {
        "wins": 1,
        "pass": false
      }
    },
    "mfe5": {
      "M2E": {
        "wins": 2,
        "pass": false
      },
      "M2R": {
        "wins": 1,
        "pass": false
      },
      "M2ER": {
        "wins": 1,
        "pass": false
      }
    }
  }
}
```
