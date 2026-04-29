#!/usr/bin/env python3
"""
测试重复值检查功能，查看是否显示行号
"""

import pandas as pd
from pathlib import Path
import sys

# 添加当前目录到模块搜索路径
sys.path.insert(0, str(Path(__file__).parent))

from file_comparison_tool import check_duplicates, read_file


def test_duplicates_with_line_numbers():
    """
    测试重复值检查功能，查看是否显示行号
    """
    print("测试重复值检查功能，查看是否显示行号...")
    print("=" * 60)
    
    # 读取包含重复值的文件
    file_path = "test_duplicates.csv"
    print(f"读取文件: {file_path}")
    
    df = read_file(file_path)
    print(f"文件内容:")
    print(df)
    print()
    
    # 检查重复值
    primary_key = "客户ID"
    try:
        check_duplicates(df, primary_key, "测试文件")
        print("未发现重复值")
    except ValueError as e:
        print("发现重复值，错误信息:")
        print(e)


if __name__ == "__main__":
    test_duplicates_with_line_numbers()
