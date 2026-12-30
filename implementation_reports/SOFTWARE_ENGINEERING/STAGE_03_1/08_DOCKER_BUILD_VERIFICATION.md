# 08 · Docker verification

**PASS on Docker Desktop Linux engine 29.10.2.** Stage 3 could not reach the engine. The initial local client could not open the `dockerDesktopLinuxEngine` named pipe. Starting Docker Desktop with `docker desktop start --timeout 100` restored engine access. There was no need for a permissions, security-policy, Dockerfile or dependency change. This establishes the availability problem for this run, without assigning an unobserved historical cause.

The early stdin archive attempt returned `LABEL must have two arguments` (exit 1, 1.482 s). Using an ordinary temporary build directory with the same Dockerfile and only application build inputs fixed the context issue. The [build driver](probes/docker-build.py.txt) excludes local settings, reports and unrelated files. Registry metadata resolved for the Python 3.14 and Node 24 Bookworm bases. Dependency layers used cache, so this does not establish a cold network build.

|Final check|Evidence|
|---|---|
|`docker build --progress=plain -t ssdss:qa31-rc-1231 .`|[Exit 0, 24.218 s](logs/docker-build.txt)|
|Image index ID|`sha256:d716c656d4b0c6e22213b1928d9d659aafb8618926c830fb87c3230263d68f0c`|
|Platform manifest|`sha256:652bd8dbdb1b140a56e70b2557277fa6fb553379e5faecd505406b074c97b8bc`|
|Container exercise|[Exit 0, 33.17 s](logs/docker-smoke.txt) · [driver](probes/docker-smoke.py.txt)|

The driver used an internal network, no published ports, isolated TLS PostgreSQL 18 and generated credentials. It checked startup through 019, non-root execution, installed timezone data, health, JavaScript and image delivery, restricted signup, owner login and rotation, submission, customer denial on management detail, administrator resolution, then the same record and review after restarting the application container. Database storage stayed online for the restart. Container requests used local HTTP with proxy context. The separate [academic journey](logs/finalhosted.txt) covers local HTTPS.

Disposable containers and the dedicated network were cleaned up. The image remains local. This exercise neither publishes the image nor verifies the Render build environment.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
