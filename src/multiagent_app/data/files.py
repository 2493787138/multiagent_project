from __future__ import annotations
import os
from typing import List


def get_available_data(folder_path: str) -> List[str]:
    """获取指定文件夹下的所有文件（不递归）。返回文件完整路径列表。"""
    file_list: List[str] = []
    if not isinstance(folder_path, str):
        return file_list
    if not os.path.exists(folder_path) or not os.path.isdir(folder_path):
        return file_list

    try:
        for item in os.listdir(folder_path):
            item_full_path = os.path.join(folder_path, item)
            if os.path.isfile(item_full_path):
                file_list.append(item_full_path)
    except Exception:
        return []
    return file_list
