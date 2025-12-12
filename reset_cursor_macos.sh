#!/bin/bash
# ============================================================
# macOS Cursor 机器码重置工具
# 
# 使用方法:
#   chmod +x reset_cursor_macos.sh
#   sudo ./reset_cursor_macos.sh
#
# 注意: 需要管理员权限
# ============================================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# 路径定义
HOME_DIR="$HOME"
STORAGE_JSON="$HOME_DIR/Library/Application Support/Cursor/User/globalStorage/storage.json"
STATE_VSCDB="$HOME_DIR/Library/Application Support/Cursor/User/globalStorage/state.vscdb"
MACHINE_ID_FILE="$HOME_DIR/Library/Application Support/Cursor/machineId"
PLATFORM_UUID_PLIST="/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist"
MAIN_JS="/Applications/Cursor.app/Contents/Resources/app/out/main.js"

# 时间戳
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# ==================== 输出函数 ====================
print_header() {
    echo -e "\n${BOLD}${BLUE}=================================================="
    echo -e "   $1"
    echo -e "==================================================${NC}\n"
}

print_info() {
    echo -e "${CYAN}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# ==================== 生成 ID 函数 ====================
generate_uuid() {
    uuidgen | tr '[:upper:]' '[:lower:]'
}

generate_uuid_upper() {
    uuidgen | tr '[:lower:]' '[:upper:]'
}

generate_hex_64() {
    # 生成 64 字符的十六进制字符串
    openssl rand -hex 32
}

generate_hex_128() {
    # 生成 128 字符的十六进制字符串
    openssl rand -hex 64
}

# ==================== 检查权限 ====================
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "此脚本需要管理员权限运行!"
        print_info "请使用: sudo $0"
        exit 1
    fi
}

# ==================== 关闭 Cursor ====================
close_cursor() {
    print_info "正在关闭 Cursor 进程..."
    pkill -9 -f "Cursor" 2>/dev/null || true
    sleep 2
    print_success "Cursor 进程已关闭"
}

# ==================== 更新 storage.json ====================
update_storage_json() {
    print_info "正在更新 storage.json..."
    
    if [ ! -f "$STORAGE_JSON" ]; then
        print_warning "文件不存在: $STORAGE_JSON"
        return 1
    fi
    
    # 备份
    cp "$STORAGE_JSON" "${STORAGE_JSON}.bak.${TIMESTAMP}"
    print_info "已备份到: ${STORAGE_JSON}.bak.${TIMESTAMP}"
    
    # 使用 Python 更新 JSON (macOS 自带 Python3)
    python3 << EOF
import json

with open("$STORAGE_JSON", "r") as f:
    data = json.load(f)

data["telemetry.devDeviceId"] = "$DEV_DEVICE_ID"
data["telemetry.macMachineId"] = "$MAC_MACHINE_ID"
data["telemetry.machineId"] = "$MACHINE_ID"
data["telemetry.sqmId"] = "$SQM_ID"

with open("$STORAGE_JSON", "w") as f:
    json.dump(data, f, indent=4)
EOF
    
    if [ $? -eq 0 ]; then
        print_success "storage.json 更新完成"
        return 0
    else
        print_error "storage.json 更新失败"
        return 1
    fi
}

# ==================== 更新 SQLite 数据库 ====================
update_sqlite_db() {
    print_info "正在更新 SQLite 数据库..."
    
    if [ ! -f "$STATE_VSCDB" ]; then
        print_warning "数据库文件不存在: $STATE_VSCDB"
        return 1
    fi
    
    # 备份
    cp "$STATE_VSCDB" "${STATE_VSCDB}.bak.${TIMESTAMP}"
    print_info "已备份到: ${STATE_VSCDB}.bak.${TIMESTAMP}"
    
    # 使用 sqlite3 更新数据库
    sqlite3 "$STATE_VSCDB" << EOF
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.devDeviceId', '$DEV_DEVICE_ID');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.macMachineId', '$MAC_MACHINE_ID');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.machineId', '$MACHINE_ID');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('telemetry.sqmId', '$SQM_ID');
INSERT OR REPLACE INTO ItemTable (key, value) VALUES ('storage.serviceMachineId', '$DEV_DEVICE_ID');
EOF
    
    if [ $? -eq 0 ]; then
        print_success "SQLite 数据库更新完成 (5 个字段)"
        return 0
    else
        print_error "SQLite 数据库更新失败"
        return 1
    fi
}

# ==================== 更新 machineId 文件 ====================
update_machine_id_file() {
    print_info "正在更新 machineId 文件..."
    
    # 确保目录存在
    mkdir -p "$(dirname "$MACHINE_ID_FILE")"
    
    # 备份
    if [ -f "$MACHINE_ID_FILE" ]; then
        cp "$MACHINE_ID_FILE" "${MACHINE_ID_FILE}.bak.${TIMESTAMP}"
        print_info "已备份到: ${MACHINE_ID_FILE}.bak.${TIMESTAMP}"
    fi
    
    # 写入新 ID
    echo -n "$DEV_DEVICE_ID" > "$MACHINE_ID_FILE"
    
    if [ $? -eq 0 ]; then
        print_success "machineId 文件更新完成"
        return 0
    else
        print_error "machineId 文件更新失败"
        return 1
    fi
}

# ==================== 更新 macOS Platform UUID ====================
update_platform_uuid() {
    print_info "正在更新 macOS Platform UUID..."
    
    if [ ! -f "$PLATFORM_UUID_PLIST" ]; then
        print_warning "Platform UUID 文件不存在: $PLATFORM_UUID_PLIST"
        print_info "这在某些 macOS 版本上是正常的"
        return 0
    fi
    
    # 使用 plutil 修改 plist
    plutil -replace UUID -string "$MAC_MACHINE_ID" "$PLATFORM_UUID_PLIST"
    
    if [ $? -eq 0 ]; then
        print_success "macOS Platform UUID 更新完成"
        return 0
    else
        print_error "macOS Platform UUID 更新失败"
        return 1
    fi
}

# ==================== Patch main.js ====================
patch_main_js() {
    print_info "正在 Patch main.js..."
    
    if [ ! -f "$MAIN_JS" ]; then
        print_error "main.js 文件不存在: $MAIN_JS"
        return 1
    fi
    
    # 检查是否已经 patch 过
    if ! grep -q "getMachineId().*\?\?" "$MAIN_JS"; then
        if grep -q "async getMachineId()" "$MAIN_JS"; then
            print_warning "main.js 似乎已经被 patch 过，跳过"
            return 0
        fi
    fi
    
    # 备份
    cp "$MAIN_JS" "${MAIN_JS}.bak.${TIMESTAMP}"
    print_info "已备份到: ${MAIN_JS}.bak.${TIMESTAMP}"
    
    # 使用 perl 进行正则替换
    # 替换 getMachineId 函数
    perl -i -pe 's/async getMachineId\(\)\{return [^?]+\?\?([^}]+)\}/async getMachineId(){return $1}/g' "$MAIN_JS"
    
    # 替换 getMacMachineId 函数
    perl -i -pe 's/async getMacMachineId\(\)\{return [^?]+\?\?([^}]+)\}/async getMacMachineId(){return $1}/g' "$MAIN_JS"
    
    # 验证
    if grep -q "async getMachineId(){return" "$MAIN_JS"; then
        print_success "main.js Patch 完成"
        return 0
    else
        print_warning "main.js Patch 可能未成功，请手动检查"
        return 1
    fi
}

# ==================== 主函数 ====================
main() {
    print_header "macOS Cursor 机器码重置工具"
    
    # 检查系统
    if [[ "$(uname)" != "Darwin" ]]; then
        print_error "此脚本仅支持 macOS!"
        exit 1
    fi
    
    # 检查权限
    check_root
    
    # 关闭 Cursor
    close_cursor
    
    # 生成新 ID
    print_header "生成新的机器标识"
    
    DEV_DEVICE_ID=$(generate_uuid)
    MACHINE_ID=$(generate_hex_64)
    MAC_MACHINE_ID=$(generate_hex_128)
    SQM_ID="{$(generate_uuid_upper)}"
    
    echo -e "  ${CYAN}telemetry.devDeviceId${NC}: ${GREEN}${DEV_DEVICE_ID}${NC}"
    echo -e "  ${CYAN}telemetry.machineId${NC}: ${GREEN}${MACHINE_ID:0:50}...${NC}"
    echo -e "  ${CYAN}telemetry.macMachineId${NC}: ${GREEN}${MAC_MACHINE_ID:0:50}...${NC}"
    echo -e "  ${CYAN}telemetry.sqmId${NC}: ${GREEN}${SQM_ID}${NC}"
    
    # 导出变量供子函数使用
    export DEV_DEVICE_ID MACHINE_ID MAC_MACHINE_ID SQM_ID
    
    # 执行重置
    print_header "开始重置"
    
    SUCCESS_COUNT=0
    TOTAL_COUNT=5
    
    # 1. 更新 storage.json
    if update_storage_json; then
        ((SUCCESS_COUNT++))
    fi
    
    # 2. 更新 SQLite 数据库
    if update_sqlite_db; then
        ((SUCCESS_COUNT++))
    fi
    
    # 3. 更新 machineId 文件
    if update_machine_id_file; then
        ((SUCCESS_COUNT++))
    fi
    
    # 4. 更新 macOS Platform UUID
    if update_platform_uuid; then
        ((SUCCESS_COUNT++))
    fi
    
    # 5. Patch main.js
    if patch_main_js; then
        ((SUCCESS_COUNT++))
    fi
    
    # 输出结果
    print_header "重置结果"
    
    echo -e "  成功: ${GREEN}${SUCCESS_COUNT}${NC} / ${TOTAL_COUNT}"
    echo ""
    
    if [ $SUCCESS_COUNT -ge 4 ]; then
        print_success "重置完成!"
        echo ""
        print_info "请重新启动 Cursor 使更改生效:"
        echo -e "  ${CYAN}open /Applications/Cursor.app${NC}"
        exit 0
    else
        print_error "重置部分失败"
        print_info "请检查错误信息并手动修复"
        exit 1
    fi
}

# 执行主函数
main "$@"
