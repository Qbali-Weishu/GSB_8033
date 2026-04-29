#!/usr/bin/env python3
"""
文件对比工具 - 用于比较两份CSV或Excel文件，找出新增、删除和修改项
"""

import argparse
import pandas as pd
from pathlib import Path


def read_file(file_path):
    """
    读取CSV或Excel文件
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    
    if file_path.suffix.lower() == '.csv':
        return pd.read_csv(file_path)
    elif file_path.suffix.lower() in ['.xlsx', '.xls']:
        return pd.read_excel(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {file_path.suffix}")


def write_file(df, file_path):
    """
    将DataFrame写入CSV或Excel文件
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    if file_path.suffix.lower() == '.csv':
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
    elif file_path.suffix.lower() in ['.xlsx', '.xls']:
        df.to_excel(file_path, index=False)
    else:
        raise ValueError(f"不支持的文件格式: {file_path.suffix}")
    
    print(f"已写入: {file_path}")


def compare_files(
    base_file, 
    target_file, 
    primary_key, 
    compare_columns=None,
    output_prefix=None
):
    """
    比较两份文件，找出新增、删除和修改项
    
    参数:
        base_file: 基准文件（第一份）
        target_file: 目标文件（第二份）
        primary_key: 主键列名
        compare_columns: 需要比较的字段列列表，如果为None则比较所有列
        output_prefix: 输出文件前缀
    """
    # 读取文件
    print(f"读取基准文件: {base_file}")
    df_base = read_file(base_file)
    
    print(f"读取目标文件: {target_file}")
    df_target = read_file(target_file)
    
    # 验证主键列存在
    if primary_key not in df_base.columns:
        raise ValueError(f"主键列 '{primary_key}' 不存在于基准文件中")
    if primary_key not in df_target.columns:
        raise ValueError(f"主键列 '{primary_key}' 不存在于目标文件中")
    
    # 确定需要比较的列
    if compare_columns is None:
        # 比较所有列（除主键）
        compare_columns = [col for col in df_base.columns if col != primary_key]
    else:
        # 验证指定的比较列存在
        for col in compare_columns:
            if col not in df_base.columns:
                raise ValueError(f"比较列 '{col}' 不存在于基准文件中")
            if col not in df_target.columns:
                raise ValueError(f"比较列 '{col}' 不存在于目标文件中")
    
    print(f"比较列: {compare_columns}")
    
    # 设置主键
    df_base = df_base.set_index(primary_key)
    df_target = df_target.set_index(primary_key)
    
    # 找出新增项（只在目标文件中存在）
    added_keys = df_target.index.difference(df_base.index)
    added_rows = df_target.loc[added_keys].reset_index()
    print(f"新增项数量: {len(added_rows)}")
    
    # 找出删除项（只在基准文件中存在）
    deleted_keys = df_base.index.difference(df_target.index)
    deleted_rows = df_base.loc[deleted_keys].reset_index()
    print(f"删除项数量: {len(deleted_rows)}")
    
    # 找出修改项（主键相同但比较字段有差异）
    common_keys = df_base.index.intersection(df_target.index)
    modified_rows = []
    
    for key in common_keys:
        base_row = df_base.loc[key]
        target_row = df_target.loc[key]
        
        # 比较指定的列
        has_diff = False
        diff_details = {}
        
        for col in compare_columns:
            # 处理NaN值的情况
            base_val = base_row[col]
            target_val = target_row[col]
            
            # 检查是否有差异
            if pd.isna(base_val) and pd.isna(target_val):
                continue  # 都是NaN，视为相同
            elif pd.isna(base_val) or pd.isna(target_val):
                has_diff = True
                diff_details[f"{col}_变化"] = f"{base_val} -> {target_val}"
            elif base_val != target_val:
                has_diff = True
                diff_details[f"{col}_变化"] = f"{base_val} -> {target_val}"
        
        if has_diff:
            # 构建修改后的行，包含原始值和变更信息
            modified_row = {primary_key: key}
            for col in df_base.columns:
                modified_row[f"{col}(基准)"] = base_row[col]
                modified_row[f"{col}(目标)"] = target_row[col]
            # 添加变更详情
            for k, v in diff_details.items():
                modified_row[k] = v
            modified_rows.append(modified_row)
    
    # 转换为DataFrame
    modified_df = pd.DataFrame(modified_rows)
    print(f"修改项数量: {len(modified_df)}")
    
    # 生成输出文件
    if output_prefix is None:
        # 使用基准文件的目录作为输出目录
        base_path = Path(base_file)
        output_prefix = base_path.parent / base_path.stem
    
    # 写入新增项
    if len(added_rows) > 0:
        added_file = f"{output_prefix}_新增项{Path(base_file).suffix}"
        write_file(added_rows, added_file)
    else:
        print("无新增项，跳过新增项文件")
    
    # 写入删除项
    if len(deleted_rows) > 0:
        deleted_file = f"{output_prefix}_删除项{Path(base_file).suffix}"
        write_file(deleted_rows, deleted_file)
    else:
        print("无删除项，跳过删除项文件")
    
    # 写入修改项
    if len(modified_df) > 0:
        modified_file = f"{output_prefix}_修改项{Path(base_file).suffix}"
        write_file(modified_df, modified_file)
    else:
        print("无修改项，跳过修改项文件")
    
    print("\n对比完成!")
    return {
        'added': added_rows,
        'deleted': deleted_rows,
        'modified': modified_df
    }


def main():
    parser = argparse.ArgumentParser(description='文件对比工具 - 比较两份CSV或Excel文件，找出新增、删除和修改项')
    
    parser.add_argument('base_file', help='基准文件（第一份）')
    parser.add_argument('target_file', help='目标文件（第二份）')
    parser.add_argument('primary_key', help='主键列名')
    parser.add_argument('--compare-columns', '-c', nargs='+', help='需要比较的字段列（可选，默认比较所有列）')
    parser.add_argument('--output-prefix', '-o', help='输出文件前缀（可选）')
    parser.add_argument('--format', '-f', choices=['csv', 'excel'], help='输出文件格式（可选，默认与基准文件相同）')
    
    args = parser.parse_args()
    
    try:
        compare_files(
            base_file=args.base_file,
            target_file=args.target_file,
            primary_key=args.primary_key,
            compare_columns=args.compare_columns,
            output_prefix=args.output_prefix
        )
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


if __name__ == '__main__':
    main()
