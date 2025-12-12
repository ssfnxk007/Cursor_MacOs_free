#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
macOS Cursor 机器码重置工具
重置 Cursor 的所有机器标识，使其被识别为新设备

使用方法:
    sudo python3 reset_cursor_macos.py

注意: 需要管理员权限才能修改系统级文件
"""

import os
import sys
import json
import uuid
import hashlib
import shutil
import sqlite3
import subprocess
import re
from datetime import datetime
from pathlib import Path


# ==================== 颜色输出 ====================
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_info(msg):
    print(f"{Colors.CYAN}ℹ️  {msg}{Colors.RESET}")


def print_success(msg):
    print(f"{Colors.GREEN}✅ {msg}{Colors.RESET}")


def print_warning(msg):
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.RESET}")


def print_error(msg):
    print(f"{Colors.RED}❌ {msg}{Colors.RESET}")


def print_header(msg):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*50}")
    print(f"   {msg}")
    print(f"{'='*50}{Colors.RESET}\n")


# ==================== 路径定义 ====================
def get_paths():
    """获取所有需要修改的文件路径"""
    home = os.path.expanduser("~")
    
    return {
        "storage_json": os.path.join(home, "Library", "Application Support", "Cursor", "User", "globalStorage", "storage.json"),
        "state_vscdb": os.path.join(home, "Library", "Application Support", "Cursor", "User", "globalStorage", "state.vscdb"),
        "machine_id_file": os.path.join(home, "Library", "Application Support", "Cursor", "machineId"),
        "platform_uuid_plist": "/var/root/Library/Preferences/SystemConfiguration/com.apple.platform.uuid.plist",
        "cursor_app_base": "/Applications/Cursor.app/Contents/Resources/app",
        "main_js": "/Applications/Cursor.app/Contents/Resources/app/out/main.js",
    }


# ==================== ID 生成 ====================
def generate_new_ids():
    """生成新的机器标识"""
    dev_device_id = str(uuid.uuid4())
    machine_id = hashlib.sha256(os.urandom(32)).hexdigest()  # 64 字符
    mac_machine_id = hashlib.sha512(os.urandom(64)).hexdigest()  # 128 字符
    sqm_id = "{" + str(uuid.uuid4()).upper() + "}"
    
    return {
        "telemetry.devDeviceId": dev_device_id,
        "telemetry.macMachineId": mac_machine_id,
        "telemetry.machineId": machine_id,
        "telemetry.sqmId": sqm_id,
        "storage.serviceMachineId": dev_device_id,
    }


# ==================== 检查权限 ====================
def check_root():
    """检查是否以 root 权限运行"""
    if os.geteuid() != 0:
        print_error("此脚本需要管理员权限运行!")
        print_info("请使用: sudo python3 reset_cursor_macos.py")
        return False
    return True


# ==================== 关闭 Cursor ====================
def close_cursor():
    """关闭 Cursor 进程"""
    print_info("正在关闭 Cursor 进程...")
    try:
        subprocess.run(["pkill", "-9", "-f", "Cursor"], capture_output=True)
        # 等待进程完全退出
        import time
        time.sleep(2)
        print_success("Cursor 进程已关闭")
        return True
    except Exception as e:
        print_warning(f"关闭 Cursor 失败: {e}")
        return False


# ==================== 更新 storage.json ====================
def update_storage_json(path, new_ids):
    """更新 storage.json 文件"""
    print_info(f"正在更新 storage.json...")
    
    if not os.path.exists(path):
        print_warning(f"文件不存在: {path}")
        return False
    
    try:
        # 备份
        backup_path = f"{path}.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(path, backup_path)
        print_info(f"已备份到: {backup_path}")
        
        # 读取并更新
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        data.update(new_ids)
        
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        
        print_success("storage.json 更新完成")
        return True
    except Exception as e:
        print_error(f"更新 storage.json 失败: {e}")
        return False


# ==================== 更新 SQLite 数据库 ====================
def update_sqlite_db(path, new_ids):
    """更新 state.vscdb SQLite 数据库"""
    print_info(f"正在更新 SQLite 数据库...")
    
    if not os.path.exists(path):
        print_warning(f"数据库文件不存在: {path}")
        return False
    
    try:
        # 备份
        backup_path = f"{path}.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(path, backup_path)
        print_info(f"已备份到: {backup_path}")
        
        conn = sqlite3.connect(path)
        cursor = conn.cursor()
        
        # 确保表存在
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ItemTable (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        # 更新所有字段
        for key, value in new_ids.items():
            cursor.execute(
                "INSERT OR REPLACE INTO ItemTable (key, value) VALUES (?, ?)",
                (key, value)
            )
            print_info(f"  更新: {key}")
        
        conn.commit()
        conn.close()
        
        print_success("SQLite 数据库更新完成 (5 个字段)")
        return True
    except Exception as e:
        print_error(f"更新 SQLite 数据库失败: {e}")
        return False


# ==================== 更新 machineId 文件 ====================
def update_machine_id_file(path, device_id):
    """更新 machineId 文件"""
    print_info(f"正在更新 machineId 文件...")
    
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # 备份
        if os.path.exists(path):
            backup_path = f"{path}.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(path, backup_path)
            print_info(f"已备份到: {backup_path}")
        
        # 写入新 ID
        with open(path, "w", encoding="utf-8") as f:
            f.write(device_id)
        
        print_success("machineId 文件更新完成")
        return True
    except Exception as e:
        print_error(f"更新 machineId 文件失败: {e}")
        return False


# ==================== 更新 macOS Platform UUID ====================
def update_platform_uuid(path, mac_machine_id):
    """更新 macOS Platform UUID plist 文件"""
    print_info(f"正在更新 macOS Platform UUID...")
    
    if not os.path.exists(path):
        print_warning(f"Platform UUID 文件不存在: {path}")
        print_info("这可能是正常的，某些 macOS 版本可能没有此文件")
        return True  # 不视为失败
    
    try:
        # 使用 plutil 命令修改 plist
        cmd = ["plutil", "-replace", "UUID", "-string", mac_machine_id, path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print_success("macOS Platform UUID 更新完成")
            return True
        else:
            print_error(f"plutil 命令失败: {result.stderr}")
            return False
    except Exception as e:
        print_error(f"更新 Platform UUID 失败: {e}")
        return False


# ==================== Patch main.js ====================
def patch_main_js(path):
    """修改 main.js，替换 getMachineId 和 getMacMachineId 函数"""
    print_info(f"正在 Patch main.js...")
    
    if not os.path.exists(path):
        print_error(f"main.js 文件不存在: {path}")
        return False
    
    try:
        # 读取文件
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 定义替换模式
        patterns = [
            (
                r"async getMachineId\(\)\{return [^?]+\?\?([^}]+)\}",
                r"async getMachineId(){return \1}",
                "getMachineId"
            ),
            (
                r"async getMacMachineId\(\)\{return [^?]+\?\?([^}]+)\}",
                r"async getMacMachineId(){return \1}",
                "getMacMachineId"
            ),
        ]
        
        # 检查是否已经 patch 过
        if not re.search(r"async getMachineId\(\)\{return [^}]+\?\?", content):
            if "async getMachineId()" in content:
                print_warning("main.js 似乎已经被 patch 过，跳过")
                return True
        
        # 备份
        backup_path = f"{path}.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(path, backup_path)
        print_info(f"已备份到: {backup_path}")
        
        # 执行替换
        modified_count = 0
        for pattern, replacement, name in patterns:
            new_content, count = re.subn(pattern, replacement, content)
            if count > 0:
                content = new_content
                modified_count += count
                print_info(f"  已替换: {name} 函数")
        
        if modified_count == 0:
            print_warning("没有找到需要替换的模式，可能版本不兼容")
            return False
        
        # 写入文件
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        
        print_success(f"main.js Patch 完成 (替换了 {modified_count} 个函数)")
        return True
    except Exception as e:
        print_error(f"Patch main.js 失败: {e}")
        return False


# ==================== 主函数 ====================
def main():
    print_header("macOS Cursor 机器码重置工具")
    
    # 检查系统
    if sys.platform != "darwin":
        print_error("此脚本仅支持 macOS!")
        return 1
    
    # 检查权限
    if not check_root():
        return 1
    
    # 获取路径
    paths = get_paths()
    
    # 关闭 Cursor
    close_cursor()
    
    # 生成新 ID
    print_header("生成新的机器标识")
    new_ids = generate_new_ids()
    
    for key, value in new_ids.items():
        print(f"  {Colors.CYAN}{key}{Colors.RESET}: {Colors.GREEN}{value[:50]}{'...' if len(value) > 50 else ''}{Colors.RESET}")
    
    # 执行重置
    print_header("开始重置")
    
    results = []
    
    # 1. 更新 storage.json
    results.append(("storage.json", update_storage_json(paths["storage_json"], new_ids)))
    
    # 2. 更新 SQLite 数据库
    results.append(("state.vscdb", update_sqlite_db(paths["state_vscdb"], new_ids)))
    
    # 3. 更新 machineId 文件
    results.append(("machineId", update_machine_id_file(
        paths["machine_id_file"], 
        new_ids["telemetry.devDeviceId"]
    )))
    
    # 4. 更新 macOS Platform UUID
    results.append(("Platform UUID", update_platform_uuid(
        paths["platform_uuid_plist"],
        new_ids["telemetry.macMachineId"]
    )))
    
    # 5. Patch main.js
    results.append(("main.js", patch_main_js(paths["main_js"])))
    
    # 输出结果
    print_header("重置结果")
    
    success_count = sum(1 for _, success in results if success)
    total_count = len(results)
    
    for name, success in results:
        status = f"{Colors.GREEN}✅ 成功{Colors.RESET}" if success else f"{Colors.RED}❌ 失败{Colors.RESET}"
        print(f"  {name}: {status}")
    
    print()
    
    if success_count >= 4:
        print_success(f"重置完成! ({success_count}/{total_count} 成功)")
        print()
        print_info("请重新启动 Cursor 使更改生效:")
        print(f"  {Colors.CYAN}open /Applications/Cursor.app{Colors.RESET}")
        return 0
    else:
        print_error(f"重置部分失败 ({success_count}/{total_count} 成功)")
        print_info("请检查错误信息并手动修复")
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n")
        print_warning("用户取消操作")
        sys.exit(130)
    except Exception as e:
        print_error(f"发生未知错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
