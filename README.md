# A TCP plateau near 510 with Shadowrocket on macOS

**English** · [简体中文](README.zh-CN.md) · [Methods and fields](docs/METHODS.md) · [Round by round](results/rounds.csv) · [Summary](results/summary.json) · [DOI 10.5281/zenodo.25651829](https://doi.org/10.5281/zenodo.25651829)

[Browse the four tables](https://huggingface.co/datasets/Antonio-Nerv/shadowrocket-tcp-plateau) · [Related analysis of TCP bursts](https://github.com/Antonio-NERV/network-observatory/tree/v1.0.0/studies/bursts)

On one Mac running a concurrent Codex workload with Shadowrocket 2.2.93 (build 3488), a filtered count of established TCP sockets **hit 510 in 97 of 1,050 snapshots**. The count never exceeded 510 under that filter.

**The plateau is visible. A hard limit of 510 or 512 inside Shadowrocket remains unverified.** At a count of 509, one request timed out and another succeeded 30 seconds later. The count alone could not predict the outcome.

![Established and pending socket counts over time and the high-count distribution. 97 snapshots reached 510.](figures/plateau.png)

## What exactly reached 510?

Many snapshots can capture the same long-lived socket. The primary count includes IPv4 TCP rows in the macOS socket table with a particular virtual source address and state `ESTABLISHED`. One upstream destination is counted separately.

| Scope | Observation | Interpretation |
|---|---|---|
| Primary filter | Peak 510, reached in 97/1,050 snapshots (9.24%) | The same peak recurred under this definition |
| Add the separate upstream bucket | Peak 516, with 156 snapshots above 512 | The peak depends on scope. These groups may use different resources |
| All recorded IPv4 established rows at moments when the primary count was 510 | 612–627 rows | The table could capture more than 510 rows. Loopback can count both ends |

We chose 500 as a descriptive cutoff after seeing the distribution. Of 200 high snapshots, 178 were at 508–510. **There are no observations from 431 through 501**, leaving the onset of any impairment unresolved.

| Within a snapshot | Lower group, 52–430 | High group, 502–510 |
|---|---:|---:|
| Snapshots | 850 | 200 |
| At least one pending handshake | 32 | 200 |
| Median number of pending handshakes | 0 | 36 |
| Codex process pending at one target | 0 | 111 |
| Local relay process pending at that target | 0 | 127 |

A socket in `SYN_SENT` may still succeed. Rows bearing the same tool-runtime label accounted for 391–402 established rows to one target during the high periods. Workload concentration and repeated sampling of the same sockets prevent treating these 200 snapshots as independent incidents.

## Did the entry path matter?

The recording contains 109 short HTTPS HEAD requests to the same target in 30 rounds. Only the final 19 included the explicit HTTP proxy. Success required curl exit code 0, HTTP 200 and successful certificate verification.

| Path | All available rounds | Four-way rounds |
|---|---:|---:|
| Default, no explicit application proxy, TUN enabled | 23/30 | 15/19 |
| Local HTTP CONNECT through the same Shadowrocket instance | 19/19 | 19/19 |
| Separate HY path | 30/30 | 19/19 |
| Separate XR path | 23/30 | 15/19 |

![In 19 matched rounds, default and XR timed out together in rounds 16 to 19. HTTP and HY succeeded throughout.](figures/paths.png)

**Look at rounds 16–19.** The default requests timed out after about six seconds without a completed TCP connect. XR timed out in those same rounds after reaching its local proxy. HTTP CONNECT and HY succeeded throughout. Other paths remained available, and shared dependencies deserve investigation.

HTTP CONNECT started roughly 59–85 ms later. Entry points, DNS, connection reuse and upstream conditions could differ. These observations do not estimate the benefit of enabling a system proxy alongside TUN or the success rate of long-running Codex streams.

## The earlier 195-second interruption

A [separate event table](data/incident.csv) shows **325 + 47 + 451 = 823 TCP route log entries** to one target in three consecutive clock seconds. The final bucket shares a second with the first recorded failure. Ordering within that bucket is unknown. The entries do not measure simultaneous open sockets.

The Codex executor recorded **194.787 seconds** from the first failure until the next recovery. A separate TCP check had already failed before the burst. During the interval, one of six TCP checks succeeded and all six HY checks succeeded. The evidence does not support a continuous machine-wide outage.

Detailed socket sampling began after recovery, with an intervening configuration change. **The socket count during the interruption is unknown.** The two episodes use separate time origins.

## Reproduce offline

Unpack the release and run these commands at the project root with Python 3.9 or later. No Python dependencies are needed. The scripts read de-identified project data without network access or inspection of system logs or proxy settings.

```sh
python3 -B analyze.py --check
python3 -B -m unittest -v
python3 -B analyze.py
```

The first command checks both result files and four SVGs byte for byte. The second runs regression tests. The third regenerates them. To export PNGs, optionally run `python3 -B render_png.py` with librsvg's `rsvg-convert` and CJK fonts installed. Font differences can change pixels.

- [Methods and data dictionary](docs/METHODS.md) cover selection, missing data, alternative explanations and passive replication.
- [Socket snapshots](data/sockets.csv) · [All requests](data/probes.csv) · [Joined rounds](results/rounds.csv) · [Figure manifest](figures/data-manifest.md)
- [Share an independent observation](CONTRIBUTING.md) using aggregates only. Counts above 510 under the same filter would be particularly useful. Please avoid stress testing.

## Provenance and attribution

This independent single-machine case study has no affiliation with Shadowrocket. The release contains relative times, counts and path categories. Raw logs, addresses, domains, accounts, configurations and request contents are withheld. Someone with the original traces could still match timing patterns.

The author uses the project pseudonym **TCP Plateau Study**. OpenAI Codex assisted with processing historical measurements, writing and running analysis and tests, plotting, drafting and translation. No new measurements were made for this publication. The [MIT license](LICENSE) covers the released package. It contains no original private logs or third-party software.
