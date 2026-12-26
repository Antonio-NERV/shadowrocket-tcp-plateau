# Share a counterexample or replication · 分享反例或复核结果

[English](README.md) · [简体中文](README.zh-CN.md)

An observation above 510 under a comparable filter would help distinguish a local plateau from a general ceiling. A lower peak from a quieter workload tells us little about capacity. Please use existing records only.

A short issue with these aggregates is enough.

- Give the app version, OS family and entry path. State whether TUN was active and whether the application explicitly selected a proxy.
- Describe the counting rule in words. Include the IP family, socket state, inclusion of upstream destinations and treatment of loopback.
- Report sample interval, coverage, missing frames, peak, number of frames at the peak and any observations above 510.
- Include both successful and unsuccessful outcomes if available, their denominators, and whether measurements share the same clock. Say what changed between comparisons.

Issues are public. Omit raw logs, screenshots, IPs, hostnames, exact timestamps, process IDs, account details, tokens, complete configs and subscription links. Do not generate traffic for this project.

## 中文

相同口径下超过 510 条的记录，有助于判断这个平台是否只出现在特定环境。低负载时峰值较低，对容量的说明有限。仅使用已有记录即可。

欢迎在公开 Issue 中提供以下汇总信息。

- 客户端版本、操作系统类别、入口方式、是否开启 TUN，以及应用是否显式指定代理。
- 用文字说明统计范围，包括 IP 版本、套接字状态、是否包含上游目标和回环。
- 采样间隔、覆盖时长、缺测帧数、峰值、峰值出现帧数，以及同口径有无超过 510 的记录。
- 如有结果，同时给出成功、失败及分母，说明时钟是否一致、对照条件有哪些变化。

请勿附原始日志、截图、地址、域名、精确时间、进程号、账号、令牌、配置或订阅链接。请勿为本项目额外发起网络请求或压测。
