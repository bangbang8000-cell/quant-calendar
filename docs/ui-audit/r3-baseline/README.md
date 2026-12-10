# R3 基线（2026-12-09）

采集环境：本地 ops `http://127.0.0.1:8000/`，admin/admin，桌面 1600×1000，浅色主题，Chromium headless。

## 1. 截图

| 文件 | 页面 |
|---|---|
| `login-light.png` | 登录页 |
| `merrill-light.png` | 策略概览 → 美林时钟 |
| `market-light.png` | 策略概览 → 大盘行情 |
| `timing-light.png` | 策略概览 → 择时雷达 |
| `ai-light.png` | 智能评估 → 概览 |
| `research-light.png` | 策略研究 → 研究概览 |
| `ops-light.png` | 运行监控 → 系统状态 |
| `shortterm-light.png` | 短线复盘 → 总览 |

## 2. DOM 与字号

| 页面 | DOM 节点 | 计算字号 ≤12px 元素（粗口径） |
|---|---:|---:|
| 美林时钟 | 480 | 135 |
| 大盘行情 | 394 | 72 |
| 择时雷达 | 516 | 111 |
| 智能评估概览 | 474 | 104 |
| 策略研究概览 | 434 | 55 |
| 运行监控状态 | 443 | 87 |
| 短线总览 | 5,325 | 4,844 |
| 短线涨停复盘 | 3,765 | 2,006 |

> 短线总览的大头是“行业强度”表：默认渲染 320 行 × 6 列，单表贡献约 4,000 节点。R3 通过默认只渲染前 20 行 + 展开查看全部，把 DOM 降到 3,500 以下。

## 3. 体积与债务

| 指标 | 实测 |
|---|---:|
| `frontend/css/app.css` | 491 KB（503,019 B） |
| dist JS 总量 | 2.52 MB |
| 首屏解码（`/assets/*` + app.css） | 2.42 MB |
| `!important` | 275 |
| 间距裸 px | 1,200 |
| 非令牌源硬编码 hex | 0（现有 `qc-allow-hardcode` 机制） |

## 4. 复现

```bash
cd quant-calendar-ops
PYTHONPATH=/tmp/pwlibs \
LD_LIBRARY_PATH=/tmp/debs/root/usr/lib/x86_64-linux-gnu \
/home/evergreen/QuantCalendar/.venv-ops/bin/python /tmp/measure_r3.py
```

`metrics.json` 为本次采集的原始 DOM 数字。
