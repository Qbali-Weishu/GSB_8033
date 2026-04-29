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
    
    参数:
        file_path: 文件路径
    
    返回:
        DataFrame
    
    说明:
        - 如果文件有后缀名，根据后缀名判断格式
        - 如果文件没有后缀名，默认使用CSV格式
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    
    suffix = file_path.suffix.lower()
    
    # 如果没有后缀名，默认使用CSV格式
    if not suffix:
        print(f"文件 '{file_path}' 没有后缀名，默认使用CSV格式读取")
        return pd.read_csv(file_path)
    elif suffix == '.csv':
        return pd.read_csv(file_path)
    elif suffix in ['.xlsx', '.xls']:
        return pd.read_excel(file_path)
    else:
        # 对于不认识的后缀名，尝试用CSV格式读取
        print(f"文件 '{file_path}' 的后缀名 '{suffix}' 不被识别，尝试使用CSV格式读取")
        return pd.read_csv(file_path)


def write_file(df, file_path, format_type=None):
    """
    将DataFrame写入CSV或Excel文件
    
    参数:
        df: 要写入的DataFrame
        file_path: 文件路径（用于确定文件名，后缀将根据format_type调整）
        format_type: 输出格式 ('csv' 或 'excel')，如果为None则根据文件路径的后缀确定
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 确定输出格式
    if format_type is None:
        suffix = file_path.suffix.lower()
        # 如果没有后缀名，默认使用CSV格式
        if not suffix:
            suffix = '.csv'
    elif format_type == 'csv':
        suffix = '.csv'
    elif format_type == 'excel':
        suffix = '.xlsx'
    else:
        # 默认使用CSV格式
        print(f"不支持的输出格式 '{format_type}'，默认使用CSV格式")
        suffix = '.csv'
    
    # 调整文件路径的后缀
    output_path = file_path.with_suffix(suffix)
    
    if suffix == '.csv':
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
    elif suffix in ['.xlsx', '.xls']:
        df.to_excel(output_path, index=False)
    else:
        # 默认使用CSV格式
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
    
    print(f"已写入: {output_path}")


def check_duplicates(df, primary_key, file_name):
    """
    检查主键列是否有重复值
    
    参数:
        df: DataFrame
        primary_key: 主键列名
        file_name: 文件名（用于错误信息）
    
    异常:
        ValueError: 如果发现重复值，抛出异常并列出重复项
    """
    duplicates = df[df.duplicated(subset=[primary_key], keep=False)]
    
    if len(duplicates) > 0:
        # 获取所有重复的主键值和它们的出现次数
        duplicate_values = duplicates[primary_key].value_counts()
        
        error_msg = f"在{file_name}中发现主键 '{primary_key}' 有重复值:\n"
        error_msg += f"重复项数量: {len(duplicate_values)} 个不同的主键值\n"
        error_msg += f"重复详情:\n"
        
        for key, count in duplicate_values.items():
            # 获取该主键值的所有行的索引（行号，从1开始计数，包括表头行）
            # DataFrame的索引是从0开始的，所以实际文件行号是索引 + 2（因为表头是第1行）
            row_indices = duplicates[duplicates[primary_key] == key].index.tolist()
            # 转换为文件行号（从1开始，表头是第1行，数据从第2行开始）
            row_numbers = [idx + 2 for idx in row_indices]
            
            error_msg += f"  - 主键值 '{key}' 出现了 {count} 次，位于行号: {row_numbers}\n"
        
        raise ValueError(error_msg)


def format_value(val):
    """
    格式化值，将NaN替换为空字符串
    
    参数:
        val: 要格式化的值
    
    返回:
        格式化后的值
    """
    if pd.isna(val):
        return ""
    return val


def compare_files(
    base_file, 
    target_file, 
    primary_key, 
    compare_columns=None,
    output_prefix=None,
    output_format=None
):
    """
    比较两份文件，找出新增、删除和修改项
    
    参数:
        base_file: 基准文件（第一份）
        target_file: 目标文件（第二份）
        primary_key: 主键列名
        compare_columns: 需要比较的字段列列表，如果为None则比较所有列
        output_prefix: 输出文件前缀
        output_format: 输出文件格式 ('csv' 或 'excel')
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
    
    # 检查主键列是否有重复值
    print(f"检查基准文件的主键列 '{primary_key}' 是否有重复值...")
    check_duplicates(df_base, primary_key, "基准文件")
    
    print(f"检查目标文件的主键列 '{primary_key}' 是否有重复值...")
    check_duplicates(df_target, primary_key, "目标文件")
    
    # 确定需要比较的列
    if compare_columns is None:
        # 比较所有列（除主键）
        base_columns = [col for col in df_base.columns if col != primary_key]
        
        # 检查目标文件是否包含所有基准文件中的列
        missing_columns = []
        for col in base_columns:
            if col not in df_target.columns:
                missing_columns.append(col)
        
        if missing_columns:
            print(f"警告: 目标文件中缺少以下列: {missing_columns}")
            print(f"这些列将不会被比较，只比较同时存在于两份文件中的列。")
            
            # 只比较同时存在于两份文件中的列
            compare_columns = [col for col in base_columns if col in df_target.columns]
            
            if not compare_columns:
                raise ValueError("没有共同的列可以比较！")
        else:
            compare_columns = base_columns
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
            
            # 格式化值，将NaN替换为空字符串
            formatted_base_val = format_value(base_val)
            formatted_target_val = format_value(target_val)
            
            # 检查是否有差异
            if pd.isna(base_val) and pd.isna(target_val):
                continue  # 都是NaN，视为相同
            elif pd.isna(base_val) or pd.isna(target_val):
                has_diff = True
                diff_details[f"{col}"] = f"{formatted_base_val} -> {formatted_target_val}"
            elif base_val != target_val:
                has_diff = True
                diff_details[f"{col}"] = f"{formatted_base_val} -> {formatted_target_val}"
        
        if has_diff:
            # 构建修改后的行，仅包含主键和变化详情
            modified_row = {primary_key: key}
            # 添加变更详情
            for k, v in diff_details.items():
                modified_row[k] = v
            modified_rows.append(modified_row)
    
    # 转换为DataFrame
    modified_df = pd.DataFrame(modified_rows)
    print(f"修改项数量: {len(modified_df)}")
    
    # 确定输出格式
    if output_format is None:
        # 未指定时，沿用基准文件格式
        base_suffix = Path(base_file).suffix.lower()
        if base_suffix == '.csv':
            output_format = 'csv'
        elif base_suffix in ['.xlsx', '.xls']:
            output_format = 'excel'
        else:
            output_format = 'csv'  # 默认使用CSV
    
    # 生成输出文件
    if output_prefix is None:
        # 使用基准文件的目录作为输出目录
        base_path = Path(base_file)
        output_prefix = base_path.parent / base_path.stem
    
    # 写入新增项
    if len(added_rows) > 0:
        added_file = f"{output_prefix}_新增项"
        write_file(added_rows, added_file, output_format)
    else:
        print("无新增项，跳过新增项文件")
    
    # 写入删除项
    if len(deleted_rows) > 0:
        deleted_file = f"{output_prefix}_删除项"
        write_file(deleted_rows, deleted_file, output_format)
    else:
        print("无删除项，跳过删除项文件")
    
    # 写入修改项
    if len(modified_df) > 0:
        modified_file = f"{output_prefix}_修改项"
        write_file(modified_df, modified_file, output_format)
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
            output_prefix=args.output_prefix,
            output_format=args.format
        )
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


if __name__ == '__main__':
    main()
