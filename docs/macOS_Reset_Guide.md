# macOS Cursor 机器码重置指南

## 概述

重置 macOS 上的 Cursor 机器码需要修改以下 **6 个位置**，缺一不可。

---

## 1. storage.json

**路径**: `~/Library/Application Support/Cursor/User/globalStorage/storage.json`

**修改内容**: 更新 4 个遥测字段

```json
{
    "telemetry.devDeviceId": "<新生成的 UUID>",
    "telemetry.macMachineId": "<新生成的 128 位十六进制>",
    "telemetry.machineId": "<新生成的 64 位十六进制>",
    "telemetry.sqmId": "{<新生成的大写 UUID>}"
}
```

**生成方式**:
```javascript
const crypto = require('crypto');
const devDeviceId = crypto.randomUUID();
const machineId = crypto.randomBytes(32).toString('hex');      // 64 字符
const macMachineId = crypto.randomBytes(64).toString('hex');   // 128 字符
const sqmId = `{${crypto.randomUUID().toUpperCase()}}`;
```

---

## 2. state.vscdb (SQLite 数据库)

**路径**: `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`

**修改内容**: 更新 `ItemTable` 表中的 5 个键值对

| Key | Value |
|-----|-------|
| `telemetry.devDeviceId` | 新 UUID |
| `telemetry.macMachineId` | 新 128 位十六进制 |
| `telemetry.machineId` | 新 64 位十六进制 |
| `telemetry.sqmId` | 新大写 UUID (带花括号) |
| `storage.serviceMachineId` | 新 UUID (同 devDeviceId) |

**SQL 命令**:
```sql
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.devDeviceId', '<value>');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.macMachineId', '<value>');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.machineId', '<value>');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.sqmId', '<value>');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('storage.serviceMachineId', '<value>');
```

---

## 3. machineId 文件

**路径**: `~/Library/Application Support/Cursor/machineId`

> ⚠️ 注意文件名大小写: `machineId` 不是 `machineid`

**修改内容**: 直接写入新的 `devDeviceId`

```bash
echo "<新 UUID>" > ~/Library/Application\ Support/Cursor/machineId
```

---

## 4. macOS Platform UUID (系统级)

**路径**: `/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist`

> ⚠️ 需要管理员权限 (sudo)

**修改内容**: 更新 plist 文件中的 `UUID` 字段

**命令**:
```bash
sudo plutil -replace UUID -string "<新 macMachineId>" "/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist"
```

**或使用 osascript 弹出授权对话框**:
```bash
osascript -e 'do shell script "plutil -replace UUID -string \"<新值>\" \"/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist\"" with administrator privileges'
```

---

## 5. main.js (Cursor 核心文件)

**路径**: `/Applications/Cursor.app/Contents/Resources/app/out/main.js`

> ⚠️ 需要管理员权限修改

**修改内容**: 使用正则替换 `getMachineId` 和 `getMacMachineId` 函数

### 原始代码模式:
```javascript
async getMachineId(){return <系统ID获取逻辑>??<备用值>}
async getMacMachineId(){return <系统ID获取逻辑>??<备用值>}
```

### 替换为:
```javascript
async getMachineId(){return <备用值>}
async getMacMachineId(){return <备用值>}
```

### 正则表达式:
```javascript
// 模式 1
/async getMachineId\(\)\{return [^?]+\?\?([^}]+)\}/g
// 替换为
'async getMachineId(){return $1}'

// 模式 2
/async getMacMachineId\(\)\{return [^?]+\?\?([^}]+)\}/g
// 替换为
'async getMacMachineId(){return $1}'
```

### 手动修改脚本:
```bash
#!/bin/bash
MAIN_JS="/Applications/Cursor.app/Contents/Resources/app/out/main.js"

# 备份
cp "$MAIN_JS" "${MAIN_JS}.backup_$(date +%Y%m%d_%H%M%S)"

# 替换
sudo perl -i -pe 's/async getMachineId\(\)\{return [^?]+\?\?([^}]+)\}/async getMachineId(){return $1}/g' "$MAIN_JS"
sudo perl -i -pe 's/async getMacMachineId\(\)\{return [^?]+\?\?([^}]+)\}/async getMacMachineId(){return $1}/g' "$MAIN_JS"
```

---

## 6. 重启 Cursor

完成以上所有修改后，必须完全退出并重新启动 Cursor。

```bash
# 强制关闭 Cursor
pkill -9 -f Cursor

# 等待几秒后重新打开
open /Applications/Cursor.app
```

---

## 完整重置流程图

```
┌─────────────────────────────────────────────────────────────┐
│                    macOS Cursor 重置流程                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. 生成新 ID                                                │
│     ├── devDeviceId (UUID)                                  │
│     ├── machineId (64 hex)                                  │
│     ├── macMachineId (128 hex)                              │
│     └── sqmId ({UUID})                                      │
│                                                             │
│  2. 更新用户数据                                              │
│     ├── storage.json (4 字段)                                │
│     ├── state.vscdb (5 字段)                                 │
│     └── machineId 文件                                       │
│                                                             │
│  3. 更新系统级 ID (需要 sudo)                                  │
│     └── com.apple.platform.uuid.plist                       │
│                                                             │
│  4. Patch main.js (需要 sudo)                                │
│     ├── getMachineId() 函数                                  │
│     └── getMacMachineId() 函数                               │
│                                                             │
│  5. 重启 Cursor                                              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 常见问题

### Q: 为什么修改后还是被检测到?
**A**: 最可能的原因:
1. 没有修改 `com.apple.platform.uuid.plist` (系统级 UUID)
2. 没有 patch `main.js` 中的函数
3. SQLite 数据库字段更新不完整

### Q: 权限不足怎么办?
**A**: 
- 系统级文件需要 `sudo` 或通过 `osascript` 获取管理员权限
- Cursor.app 内的文件可能需要先修改权限: `sudo chmod -R 777 /Applications/Cursor.app`

### Q: machineId 文件名大小写重要吗?
**A**: macOS 默认 APFS 文件系统区分大小写，必须使用 `machineId` (大写 I)

---

## 文件路径汇总

| 文件 | 路径 | 权限要求 |
|------|------|----------|
| storage.json | `~/Library/Application Support/Cursor/User/globalStorage/storage.json` | 用户 |
| state.vscdb | `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb` | 用户 |
| machineId | `~/Library/Application Support/Cursor/machineId` | 用户 |
| Platform UUID | `/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist` | root |
| main.js | `/Applications/Cursor.app/Contents/Resources/app/out/main.js` | root |
