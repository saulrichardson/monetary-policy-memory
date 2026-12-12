# RBA RDP 2025-02 source files

Retrieved 2026-12-08 from rba.gov.au (RBA copyright and disclaimer notice applies; retained for research verification only, not for redistribution).

| File | URL | Bytes | SHA-256 |
|---|---|---:|---|
| rdp2025-02.pdf | https://www.rba.gov.au/publications/rdp/2025/pdf/rdp2025-02.pdf | 1711333 | dd68cf58242be3a2a899871225ae84e04d548706c8c35259b01ef54ed6190f92 |
| rdp-2025-02-read-me.pdf | https://www.rba.gov.au/publications/rdp/2025/2025-02/rdp-2025-02-read-me.pdf | 195027 | bd5616ddb58d9641af7331ad01999e668ab5600cf8fe219f76f755e022011350 |

## Supplementary zip (not retained)

https://www.rba.gov.au/publications/rdp/2025/2025-02/rdp-2025-02-supplementary-information.zip
— 1,909,896,113 bytes, Last-Modified 2025-04-02 03:38:08 GMT. MATLAB 2023a + Dynare 6.1.

`supplementary_zip_listing.txt` is the zip's central-directory listing (605 entries), read via HTTP
range requests (~92 KB transferred). Extracting individual members by range request was then
refused by the site (HTTP 403); we did not attempt to work around that.

Files needed for the published-benchmark gate (Stage C), all small:
- `Robust optimal policy - .../perf_info_osr.mod`, `perf_info_opt.mod` (Tables D1–D2)
- `.../imp_info_osr.mod`, `imp_info_opt.mod` (Tables 3–4; pins down the imperfect-information timing)
- `.../osr_loop_*.m`, `osr1_dist.m`, `osr_obj_dist.m`, `make_grid.m`, `Results/`
- `rdp-2025-02-graph-data.xlsx`

To obtain them: download the full zip once in a normal browser (≈1.9 GB) and extract only the
files above into `supplementary_subset/`, recording SHA-256 for each.
