# Cursor macOS 机器码重置工具

一键重置 macOS 上 Cursor 编辑器的机器标识，使其被识别为新设备。

## 🚀 一键运行

```bash
curl -fsSL https://raw.githubusercontent.com/ssfnxk007/Cursor_MacOs_free/main/reset_cursor_macos.sh | sudo bash
```

## 📦 手动安装

```bash
# 克隆仓库
git clone https://github.com/ssfnxk007/Cursor_MacOs_free.git
cd Cursor_MacOs_free

# 添加执行权限
chmod +x reset_cursor_macos.sh

# 运行 (需要管理员权限)
sudo ./reset_cursor_macos.sh
```

## 📋 功能说明

此脚本会重置以下内容：

| 项目 | 路径 | 说明 |
|------|------|------|
| storage.json | `~/Library/Application Support/Cursor/User/globalStorage/storage.json` | 4 个遥测字段 |
| state.vscdb | `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb` | 5 个数据库字段 |
| machineId | `~/Library/Application Support/Cursor/machineId` | 设备 ID 文件 |
| Platform UUID | `/var/root/.../com.apple.platform.uuid.plist` | 系统级 UUID |
| main.js | `/Applications/Cursor.app/.../main.js` | Patch 机器码获取函数 |

## ⚠️ 注意事项

1. **需要管理员权限** - 脚本需要修改系统级文件
2. **会自动关闭 Cursor** - 运行前请保存工作
3. **自动备份** - 所有修改的文件都会自动备份
4. **仅支持 macOS** - 此脚本仅适用于 macOS 系统

## 🔧 系统要求

- macOS 10.15+ (Catalina 或更高版本)
- Cursor 编辑器已安装
- 终端管理员权限

## 📁 文件说明

```
.
├── README.md                 # 说明文档
├── reset_cursor_macos.sh     # Shell 脚本 (推荐)
├── reset_cursor_macos.py     # Python 脚本 (备用)
└── docs/
    └── macOS_Reset_Guide.md  # 详细技术文档
```

## 🔄 恢复备份

如果需要恢复，备份文件位于原文件同目录，格式为 `*.bak.YYYYMMDD_HHMMSS`

```bash
# 示例：恢复 storage.json
cp ~/Library/Application\ Support/Cursor/User/globalStorage/storage.json.bak.* \
   ~/Library/Application\ Support/Cursor/User/globalStorage/storage.json
```

## 📜 许可证

MIT License

## ⭐ Star History

如果这个项目对你有帮助，请给个 Star ⭐
