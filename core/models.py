# 数据模型定义：Category / Goal / Task / TimeLog 四个数据类
from dataclasses import dataclass
from typing import Optional


@dataclass
class Category:
    id: Optional[int] = None
    name: str = ''
    color: str = '#5C6BC0'
    icon: str = ''
    sort_order: int = 0
    is_system: int = 0
    created_at: str = ''


@dataclass
class Goal:
    id: Optional[int] = None
    title: str = ''
    description: str = ''
    level: str = ''
    period: str = ''
    category_id: Optional[int] = None
    is_done: int = 0
    created_at: str = ''


@dataclass
class Task:
    id: Optional[int] = None
    title: str = ''
    note: str = ''
    category_id: Optional[int] = None
    goal_id: Optional[int] = None
    date: str = ''
    original_date: str = ''
    estimated_min: int = 0
    is_done: int = 0
    done_at: Optional[str] = None
    is_postponed: int = 0
    postpone_count: int = 0
    sort_order: int = 0
    created_at: str = ''


@dataclass
class TimeLog:
    id: Optional[int] = None
    task_id: int = 0
    started_at: str = ''
    ended_at: Optional[str] = None
    duration_s: int = 0
