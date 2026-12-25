托管 DJBox 云库（加密 vip_folder.bin）与补库合并管线

- `vip_folder.bin` 客户端拉取的加密库（XXTEA）
- `pointer.json` 版本指针（ver/count/md5）
- `data/lib.jsonl` (id, folder) 全量基线
- `tools/` 合并管线：fetch(KV) -> merge -> mkbin -> pointer -> ack
- `.github/workflows/build-lib.yml` 每天 UTC19:00 自动补库
