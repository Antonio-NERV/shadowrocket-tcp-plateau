[Project overview](../README.md) · [中文方法与数据字典](METHODS.zh-CN.md)

# Methods and data dictionary

This is a retrospective case study on one Mac running Shadowrocket. The question is how often a particular socket count sat near 510 and what else was observed at those times. The study uses existing records. No new requests or load tests were run for this analysis.

## Two separate windows

| Window | Public data | Clock origin | What can be compared |
| --- | --- | --- | --- |
| A · Earlier incident | [incident.csv](../data/incident.csv) | Start of the last of three one-second log buckets | Route log volume, executor state changes and sampled connectivity |
| B · Later observation | [sockets.csv](../data/sockets.csv) and [probes.csv](../data/probes.csv) | First retained socket snapshot | Socket counts and near-simultaneous HTTP checks |

The detailed socket series began after the executor reconnected. Each window has its own zero. **There is no socket snapshot for the earlier incident.** The records cannot tell us whether the count reached 510 during that incident.

## A · Earlier incident

Each row of `incident.csv` has a relative time `t_ms` in milliseconds, an `event` name and a numeric `value`. The file contains a selected event window. An absent event supplies no measurement.

| Event | Meaning of `value` |
| --- | --- |
| `route_rows` | Count of Shadowrocket log rows marked `TCP Stream` for one exact destination and service. The timestamp labels the start of a one-second bucket. |
| `executor_up` | A recorded Codex executor failure marker (0) or a return to the connected state (1). Repeated failures can occur within a single recovery interval. |
| `tcp_ok` | The separate network monitor recorded a TCP timing value (1) or a null timing value (0). The flag alone does not identify why the timing was missing. |
| `hy_ok`, `xr_ok` | Boolean check results from two monitored paths, encoded as 1 for success and 0 for failure. These are historical monitor flags, separate from the later HTTP checks. |

The three buckets contain 325, 47 and 451 rows. Their sum of **823** measures logged events. They were neither filtered by initiating process nor deduplicated by connection identifier. They give no count of simultaneous sessions or successful handshakes. The first executor failure falls *inside* the final bucket. The ordering of its 451 rows relative to the failure is unknown.

The first failure at +226 ms and the subsequent connected marker at +195,013 ms span **194.787 seconds**. Nine failure markers fall in this single interval. Its endpoints describe logged executor states. They do not measure continuous loss of connectivity across the device.

The eight monitor samples run from the last check before the first failure through the first check after recovery. At −7,153 ms, before the three buckets, both `tcp_ok` and `xr_ok` were already 0. At +111,300 ms both were 1. All eight `hy_ok` values were 1. These observations argue against a simple account in which the burst started a complete outage. The monitor cannot establish what happened between checks.

## B · Socket snapshots

The historical collector counted IPv4 socket rows in macOS `netstat` output, grouped by whole-second capture markers. It assigned rows matching a designated remote peer to a separate group first. Of the remaining rows, it selected those matching one local virtual-interface address. This address filter is a proxy for TUN traffic. No packet trace or application-internal connection table validates the mapping.

| Field in `sockets.csv` | Definition |
| --- | --- |
| `t_s` | Whole seconds from the first snapshot, 0 through 1,081. |
| `est` | Selected virtual-interface TCP rows in `ESTABLISHED`, excluding the designated peer. This is the measure that peaks at 510. |
| `syn` | Same filter, state `SYN_SENT`. The local TCP stack is waiting for a handshake response. |
| `peer_est` | Established rows matching the designated remote peer, across local addresses. |
| `all_est` | Sum of all IPv4 established row groups, including `est`, `peer_est`, loopback and other traffic. Both ends of a local connection can appear. |
| `tool_est` | Established rows matching a tool-runtime process label and one selected destination. |
| `client_syn` | Pending rows in `SYN_SENT` matching a client process label at that destination. |
| `relay_syn` | Pending rows in `SYN_SENT` matching a local relay process label at that destination. |

The last three fields use process text and a destination filter independent of the interface grouping. Do not add them to the interface counts. They cannot attribute all traffic to Codex. A pending row can persist across snapshots. Its presence alone establishes neither a new attempt in that second nor an eventual failure.

### Counting the plateau

- There are 1,050 snapshots across 1,082 possible seconds. The 32 missing seconds remain missing. No values were interpolated.
- We chose `est >= 500` after inspecting the distribution. There are 200 high snapshots (502–510), 850 others (52–430) and none in between. Any integer threshold from 431 through 502 gives this same split. This is a descriptive grouping.
- Of the 200 high snapshots, 97 show exactly 510. The first snapshot is already high. Grouping adjacent **recorded rows** gives blocks of 54, 139 and 7 observations. Splitting at every missing second gives 11 runs. These are correlated samples, so the count of frames cannot serve as a count of independent incidents.
- At `est = 510`, `all_est` ranges from 612 to 627. This rules out a simple 510-row truncation of the entire captured table. A limit on a subset, a workload ceiling, resource contention or a sampling effect remains possible.

## B · HTTP checks

Historical checks used fresh curl processes to send unauthenticated HTTP/1.1 HEAD requests over TLS to the same public resource. The connection timeout was 6 seconds and the total timeout was 9 seconds. These checks measured short requests. They do not measure streaming reliability or sustained Codex throughput.

| Field in `probes.csv` | Definition |
| --- | --- |
| `round` | Scheduled check number, 1–30, approximately 30 seconds apart. |
| `t_s` | Whole second in which the round's default check was launched, relative to the socket clock. Negative values precede the first snapshot. |
| `path` | `default` bypassed curl's explicit proxy selection, so OS routing could still apply. `http` used an explicit local Shadowrocket HTTP listener. `hy` and `xr` used two separate local SOCKS paths with proxy-side name resolution. |
| `offset_ms` | Launch timestamp minus the default launch timestamp in the same round, in milliseconds. A negative value means an earlier launch. |
| `rc` | curl exit code. Here 0 denotes completion and 28 denotes timeout. |
| `status` | HTTP response code. A missing response reported as `000` is stored as integer 0. |
| `connect_ms` | Cumulative curl time to connect to the first TCP peer, which can be a local proxy. |
| `tls_ms` | Cumulative curl time through the TLS handshake. |
| `total_ms` | Time reported by curl through completion or failure, in milliseconds. |
| `verify` | Raw curl TLS verification result. A zero alone cannot establish a completed handshake. |

A successful check requires `rc = 0`, `status = 200` and `verify = 0` together. Zero connect or TLS timing can mean that the stage was never completed. Comparing local-proxy connect times with direct TCP connect times would compare different endpoints. A timeout censors the unobserved completion time.

### Pairing and controls

All 30 rounds have three paths. The explicit HTTP collector joined in round 12 after checking listener ownership. Only rounds 12–30 have all four paths, giving 19 paired rounds and 109 requests overall. The HTTP launches lagged the default by 59.245–85.096 ms. Matching the machine, target, method, timeouts and approximate launch time reduces some variation. DNS handling, upstream route, proxy processing and background demand can still differ.

Join the two files by exact `t_s`. The first three rounds precede the socket series. Round 30 falls in a missing second. Keep those rounds in request totals and omit them from comparisons requiring a socket count. This leaves 26 matched rounds, including 18 with all four paths. The shared second does not establish event order within it.

Of the seven matched high rounds, the default path timed out five times and succeeded twice. It succeeded in all 19 matched lower rounds. In the four-path subset, the default and `xr` paths timed out together in rounds 16–19. At +450 s and +480 s, `est` was 509 both times, yet the default check timed out and then succeeded. Correlated failures, sparse sampling and a changing workload preclude a causal threshold estimate or a ranking of clients, stacks or protocols.

## What can be verified

Readers can recompute the counts, timings, groupings and matches above from the three CSVs. The public release omits raw log lines, destinations, process identifiers, absolute timestamps, credentials and configurations. It cannot independently establish how every original socket was classified, recover missing seconds or inspect internal allocation limits.

For a passive comparison with existing records, keep the same counting rule, record missing coverage and separate windows by client, routing mode, network, upstream path, workload and duration. Look for observations above 510 under the same definition, high counts with successful requests, and failures at lower counts. Report both matches and counterexamples. Do not post raw logs or configuration exports.
