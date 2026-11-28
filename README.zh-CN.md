# Interview Result Checker（面试结果查询器）

[English](README.md) | 简体中文

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Shiny](https://img.shields.io/badge/Shiny-for%20Python-0052CC)](https://shiny.posit.co/py/)
[![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Last commit](https://img.shields.io/github/last-commit/colinzyang/ShinyResultChecker)](https://github.com/colinzyang/ShinyResultChecker/commits/main)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一个用于发布招新/面试结果的 [Shiny for Python](https://shiny.posit.co/py/) 小型模板应用。学生输入学号即可查询是否通过；在设定的发布时刻之前，页面显示实时倒计时，查询按钮保持禁用。

> **本仓库是社区模板。** 内置的 CSV、二维码和链接均为占位内容（`DEMO…` 学号、`example.com`）。正式启用前请替换为你自己的数据 — 见[自定义](#自定义)。

## 功能特性

- **服务端强制执行的倒计时门禁** — 到达设定的发布时刻之前 Check 按钮保持禁用；服务器还会独立拒绝过早的查询，因此修改浏览器无法提前解锁结果。
- **宽容的学号匹配** — 自动去除首尾空格、忽略大小写，并保留前导零（学号始终按文本读取，绝不转为数字）。
- **四种结果** — 通过、未入选、学号不存在、系统错误弹窗。
- **单一 CSV 数据源** — 替换一个文件即可发布新一轮结果；文件缺失或损坏时应用在启动阶段即报错停止，而不是对全体学生静默返回 "ID Not Found"。
- **闲置会话自动回收** — 长时间无活动的会话自动关闭，避免按量计费的主机（如 shinyapps.io）为挂着的倒计时页面白白消耗时长。
- **零第三方资源** — 使用系统字体与内联 SVG 图标；即使所有 CDN 均不可达，页面也能完整加载。
- **配置集中** — 所有面向用户的文案都集中在 [`result_checker/config.py`](result_checker/config.py)。

## 快速开始

Python 3.11+（当前未锁版本的 `shiny`/`pandas` 分别要求 3.10/3.11；旧版本组合可运行在旧版 Python 上）：

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
shiny run app.py                 # → http://127.0.0.1:8000
```

然后用 [`data/result.csv`](data/result.csv) 里的示例学号试一试：

| 输入        | 结果           | 原因                                              |
| ----------- | -------------- | ------------------------------------------------- |
| `DEMO001`   | ✅ 通过         | `Result` 为 `1`                                   |
| `demo004`   | ✅ 通过         | 该行以小写存储 — 匹配不区分大小写                  |
| `000105`    | ✅ 通过         | 学号按文本读取，前导零得以保留                    |
| `DEMO006`   | ❌ 未入选       | `Result` 为 `0`                                   |
| `DEMO011`   | ❌ 未入选       | 空白 `Result` 视为 `0`                            |
| `DEMO012`   | ❌ 未入选       | 非数字 `Result`（`pending`）视为 `0`              |
| `424242`    | ⚠️ 学号不存在   | CSV 中不存在的任意学号                           |

## 工作原理

```text
data/result.csv ──▶ result_checker/data.py ──▶ results_data（启动时一次性载入）
                                                      │
浏览器 ──▶ result_checker/ui.py（页面布局） ──▶ result_checker/server.py
            static/css/styles.css                │  规范化学号、执行查询、
            static/js/countdown.js               └─ 以弹窗返回结果
```

1. **启动** — `result_checker/data.py` 将 CSV 一次性读入按规范化学号索引的 DataFrame。文件损坏会在启动时报错；修改 CSV 后需要重启。
2. **发布门禁** — `config.py` 中的 `RELEASE_AT`（带时区，见 `RELEASE_TIMEZONE`）注入页面成为 `window.RELEASE_AT`；`static/js/countdown.js` 倒计时到该绝对时刻后隐藏倒计时并启用 Check 按钮。服务器在每次查询时*同样*校验时钟，因此即使访客绕过客户端逻辑，门禁依然有效。
3. **查询** — 服务器将输入的学号规范化（`.strip().upper()`），在 DataFrame 中查找，并通过 `server.py` 里的 `build_*_modal()` 函数显示对应的弹窗。

**结果语义：** 只有数字 `1` 表示*通过*。其他任何值 — `0`、空白或非数字 — 一律表示*未入选*。

## 项目结构

```text
.
├── app.py                     # 入口：App(app_ui, server, static_assets)
├── result_checker/            # 应用包
│   ├── config.py              # 发布时刻、闲置超时、CSV 路径、全部文案
│   ├── data.py                # load_results() → results_data（失败即报错）
│   ├── ui.py                  # app_ui：样式表、发布引导脚本、查询表单
│   └── server.py              # server()：发布门禁、查询、弹窗构建
├── data/
│   └── result.csv             # 占位示例记录（StudentID,Result）
├── static/                    # 挂载于 /static
│   ├── css/styles.css         # 全部样式，主题经 :root 变量定义
│   ├── js/countdown.js        # 客户端倒计时 + 按钮解锁
│   └── example-qr.png         # 通过弹窗中展示的占位二维码
├── scripts/
│   └── loadtest.py            # 并发会话压测（仅开发用）
├── tests/                     # pytest 单元测试（查询、加载器、弹窗）
├── requirements.txt           # 运行时依赖（shiny、pandas）
├── requirements-dev.txt       # 开发依赖（pytest、websockets）
├── README.md                  # 英文文档
└── README.zh-CN.md            # 中文文档
```

## 自定义

| 想修改的内容               | 修改位置                                                            |
| -------------------------- | ------------------------------------------------------------------- |
| 结果数据本身               | `data/result.csv` — 保留 `StudentID,Result` 表头                    |
| 发布时间 / 时区            | `result_checker/config.py` 中的 `RELEASE_AT` 与 `RELEASE_TIMEZONE`  |
| 闲置会话超时               | `result_checker/config.py` 中的 `SESSION_IDLE_TIMEOUT_SECONDS`      |
| 弹窗文案、日期、链接       | `result_checker/config.py` 中的常量                                 |
| 二维码                     | 替换 `static/example-qr.png`（或更新 `server.py` 中的 `src`）        |
| 颜色与字体                 | `static/css/styles.css` 中的 `:root` 自定义属性                     |

发布新一轮结果：替换 `data/result.csv`，把 `RELEASE_AT` 设为新的发布时刻，重新部署即可。

## 举办一场真实活动（使用教程）

用本模板发布一轮结果的实操清单。

1. **准备 CSV。** 两列数据、`StudentID,Result` 表头；`1` = 通过，其余一律视为未入选。请直接从源系统导出 CSV — **不要**经 Excel 中转保存：Excel 会把纯数字长学号改写成科学计数法（如 `510683…` → `5.10683E+17`）并吞掉前导零，悄无声息地毁掉这些学生的查询。
2. **设定发布时刻。** `result_checker/config.py` 中的 `RELEASE_AT` 与 `RELEASE_TIMEZONE`。倒计时在全球每位访客的本地时间同一绝对时刻结束；建议比你对外宣布的时间留一点余量（如宣布"中午 12 点"就设 12:00:30）。
3. **本地彩排。** 把 `RELEASE_AT` 设为几分钟后并 `shiny run app.py`：观察倒计时跳动、确认按钮按时解锁，然后依次试通过/未入选/乱填/留空四种输入。之后再改回真实时间。
4. **替换占位内容。** 群链接、二维码图片、组织名称、结束语 — 都在 `config.py` / `static/`（见[自定义](#自定义)）。
5. **（可选）压测。** 想要自己的数据就用 `scripts/loadtest.py` 对本地实例跑一轮（见[性能与扩容](#性能与扩容)）。
6. **部署到你自己的账号** — 见[部署](#部署)。
7. **放榜日。** 不要改了 `data/result.csv` 就等着生效 — CSV 只在启动时读取一次，修数据意味着重新部署（约一分钟）。如果逼近免费档活跃小时上限，留意控制台的 *Account → Usage*。
8. **收尾。** 流量停止后应用会自动休眠。下一轮只需替换 CSV、更新 `RELEASE_AT`、重新部署*同一个*应用 — 5 个应用的上限是按应用计，不是按轮次计。

## 性能与扩容

本应用的负载形态是*放榜洪峰*：所有人同一时刻涌入，每人只做一次内存查询。这对该设计而言几乎是理想场景 — 结果表在启动时一次性载入，并被所有会话只读共享。

使用 [scripts/loadtest.py](scripts/loadtest.py) 实测（模拟会话使用真实的 Shiny websocket 协议，单 worker，2023 年开发机）：

| 并发会话数 | 全部响应完成 | 延迟（p50 / p95） | 服务器内存      |
| ---------- | ------------ | ----------------- | --------------- |
| 100        | 0.20 s       | 34 / 43 ms        | ~108 KB/会话    |
| 300        | 0.42 s       | 100 / 125 ms      | ~90 KB/会话     |
| 1000       | 1.4 s        | 336 / 492 ms      | 总计 ~115 MB    |

单个约 1 GB 的实例即可从容承接全体受众同时查询。需要更大容量（自托管部署）时可以运行多个 worker — 数据为进程内只读，worker 数量可线性扩展：

```bash
.venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

自行复测：

```bash
pip install -r requirements-dev.txt
.venv/bin/shiny run app.py &                    # 启动服务器
PID=$(lsof -ti tcp:8000 -sTCP:LISTEN)           # 找到进程号
.venv/bin/python scripts/loadtest.py --n 300 --pid $PID
```

在按量计费的主机上，瓶颈很少是算力 — *闲置*会话才是（参见 [shinyapps.io active hours](https://www.shinyapps.io/#pricing)）。本模板通过上文提到的闲置会话回收来缓解；终极方案是把倒计时页面做成纯静态站点，仅在放榜时刻才指向 Shiny 应用，让洪峰到来之前不存在任何 Shiny 会话。

### 免费档容量报告（shinyapps.io，理论估算）

将上述实测数据与平台公开限额相结合 — 免费档：**每月 25 活跃小时、5 个应用、默认 1024 MB "large" 实例、不对 CPU 做任何承诺**（[定价](https://www.shinyapps.io/#pricing)、[实例文档](https://docs.posit.co/shinyapps.io/guide/applications/)）：

| 资源       | 免费档额度               | 本应用（实测）                    | 理论结论                                            |
| ---------- | ------------------------ | --------------------------------- | --------------------------------------------------- |
| 内存        | 每实例 1,024 MB          | ~111 MB 基线 + 每会话 ~0.1 MB     | 上限 ≈ 7,000 个挂机会话；~1,000–2,000 并发可保持亚秒响应 |
| 并发        | 单实例（Basic 档起可加实例） | 1,000 次点击 1.4 秒内全部响应 | 整个院系同时查询无压力                              |
| 活跃小时    | 每月 25 小时             | 每场活动约 1–1.5 小时（600 秒回收下） | 每月约 15–20 场发布活动                          |

解读要点：

- **活跃小时**指实例处于运行状态的时长，且*最后一条连接关闭之后*还有 15 分钟的闲置排空也计入（单个用户访问 15 分钟 = 消耗 0.5 活跃小时）。在默认 600 秒回收配置下，一场活动的成本大致为：流量窗口 + ≤10 分钟回收尾巴 + 15 分钟平台闲置超时。若关闭回收，一场"学生早上挂页等到中午"的活动自己就能烧掉 3–4 小时。
- 免费档超出 25 小时后**所有应用会被暂停到下一个月度周期** — 请提前规划日历，别在放榜日才发现。
- 延迟数据测自 2023 年开发机；托管主机 CPU 规格未公开且通常更慢，故应把 RTT 视为乐观上界。每会话内存（~0.1 MB）的数字可直接沿用。
- 以上是基于单 worker 实测模型的估算，并非平台行为的保证；大型活动前可用 `scripts/loadtest.py` 对预发部署再验证一次。

## 部署

应用可部署到任何 Shiny 主机。托管道请使用**你自己的 [shinyapps.io](https://www.shinyapps.io/) 账号** — 本模板是社区代码，不自带服务器，每位组织者都部署自己的副本。（Posit 已宣布 shinyapps.io 未来将并入 [Connect Cloud](https://connect.posit.cloud/)；撰写本文时两者均可用，存量应用不受影响。）托管的步骤如下：

1. 在 <https://www.shinyapps.io> **注册**（免费档即可试用；正式放榜流量请对照 [定价页](https://www.shinyapps.io/#pricing)）。
2. **获取凭据**：在控制台打开 *Account → Tokens*，创建一对 token/secret。
3. 在仓库根目录**认证并部署**：

   ```bash
   pip install rsconnect-python
   rsconnect add --name my-shinyapps \
       --account <你的账号名> \
       --token <你的token> --secret <你的secret>
   rsconnect deploy shiny .
   ```

部署后应用位于 `https://<你的账号>.shinyapps.io/<应用名>/`，运行在*你自己的*账号与配额之下。

CLI 创建的 `rsconnect-python/` 文件夹保存本地部署记录（账号名、应用 id），已被 git 忽略，因此你的凭据与部署状态永远不会进入仓库。也可以部署到 Posit Connect，或用 `uvicorn app:app --workers N` 部署到任意服务器（见[性能与扩容](#性能与扩容)）。

## 已知限制

- **结果可被脚本化枚举。** 学号是低熵值（短数字串），且发布后查询端点会应答任意学号，因此有决心的访客可以暴力枚举出完整通过名单。这是公开 ID 查询模式的固有属性；限流或每人随机查询码可以缓解，但为了保持模板极简而有意未做。
- CSV 在导入时一次性读取；修改数据需要重启或重新部署。
- 发布门禁信任服务器时钟。若服务器时钟有误，门禁会在错误时刻开启（使用 NTP 同步的主机无此问题）。
- 闲置会话会在 `SESSION_IDLE_TIMEOUT_SECONDS` 后被关闭；稍后回来再次点击的访客会看到 Shiny 的重连提示，需要刷新页面。
- 查询结果经 websocket 以渲染后的弹窗 HTML 下发 — 熟悉 devtools 的学生也只能读到*自己*的结果，因为 CSV 本身从不离开服务器。

## 开发

```bash
pip install -r requirements-dev.txt
pytest            # 23 个单元测试：查询契约、加载器快速失败、弹窗构建
```

[CI](https://github.com/colinzyang/ShinyResultChecker/actions) 会在每次推送和
Pull Request 时自动运行测试。并发行为请用 [scripts/loadtest.py](scripts/loadtest.py)
对本地实例压测（见[性能与扩容](#性能与扩容)）。

## 许可证

以 [MIT License](LICENSE) 发布 — 你可以自由使用、修改和再分发本模板（包括用于你自己的活动），只需保留许可证声明。
