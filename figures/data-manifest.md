# Figure data / 图表数据

All inputs are de-identified historical measurements from one Mac. Both language versions use identical values. There is no synthetic or interpolated data.

所有图表都使用同一台 Mac 的脱敏历史实测数据。中英文图表数值相同，未生成模拟数据，也未对空缺插值。

| Figure / 图 | Input / 输入 | Fields / 字段 | Output stems / 文件名 |
|---|---|---|---|
| 1 · Timeline and distribution / 时间线与分布 | [sockets.csv](../data/sockets.csv) | `t_s`, `est`, `syn` | `plateau`, `plateau.zh-CN` |
| 2 · Paired paths / 配对入口 | [probes.csv](../data/probes.csv) + [sockets.csv](../data/sockets.csv) | `round`, `path`, `rc`, `status`, `verify`, `t_s`, `est`, `syn` | `paths`, `paths.zh-CN` |

1. **Filtered sockets.** Panel A breaks the lines at missing seconds. Panel B counts snapshots per integer from 500 to two above the observed peak. Empty bins at 511 and 512 show zero observations. The 500 cutoff was chosen after inspecting this recording.
2. **Matched requests.** Each column is one round with all four paths. Eleven earlier rounds lack HTTP CONNECT. Success requires curl exit 0, HTTP 200 and verification result 0. Crosses indicate exit 28. Counts are matched by the default request's starting second only. A dash denotes a missing snapshot. Bold counts mark seconds with at least 500 filtered established rows.

1. **套接字筛选计数。** A 图在缺测秒断开。B 图从 500 起按整数统计帧数，显示至观测峰值加二。511 和 512 两档均未观测到。500 是查看本次记录后选取的分组界线。
2. **请求配对。** 每列为四条路径都有记录的一轮。此前 11 轮没有显式 HTTP 入口。圆点表示 curl 退出码为 0 、HTTP 状态为 200 且证书校验结果为 0，叉号表示退出码 28。仅按默认请求启动时的整秒匹配快照，破折号表示缺测，粗体表示该秒已建立连接筛选计数至少为 500。

[analyze.py](../analyze.py) calls [charts.py](../charts.py) for SVG output. [render_png.py](../render_png.py) rasterizes each SVG as a PNG. Font availability may affect the PNG rendering.

[analyze.py](../analyze.py) 调用 [charts.py](../charts.py) 生成 SVG，[render_png.py](../render_png.py) 将各图转成 PNG。不同系统的字体可能影响 PNG 渲染。
