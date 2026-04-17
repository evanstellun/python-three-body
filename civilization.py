from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum
import json
import os


class CivilizationStage(Enum):
    PRIMITIVE = "原始时代"
    FEUDAL = "封建时代"
    STEAM = "蒸汽时代"
    ELECTRIC = "电气时代"
    ATOMIC = "原子时代"
    INFORMATION = "信息时代"
    INTERSTELLAR = "星际探索时代"


class DestructionType(Enum):
    HIGH_TEMP = "高温毁灭"
    LOW_TEMP = "低温毁灭"
    EXPLOSION = "被恒星爆炸毁灭"
    FRAGMENT_IMPACT = "被碎片撞击毁灭"
    STAR_EATEN = "行星被恒星吞噬"
    OBSERVER_CLOSED = "被观察者关闭"
    ESCAPED = "成功飞向新家园"


STAGE_DURATIONS = {
    CivilizationStage.PRIMITIVE: 100,
    CivilizationStage.FEUDAL: 200,
    CivilizationStage.STEAM: 150,
    CivilizationStage.ELECTRIC: 120,
    CivilizationStage.ATOMIC: 80,
    CivilizationStage.INFORMATION: 100,
    CivilizationStage.INTERSTELLAR: 200
}


@dataclass
class CivilizationRecord:
    id: int
    destruction_type: DestructionType
    duration: float
    final_stage: CivilizationStage
    description: str = ""


@dataclass
class Civilization:
    id: int = 1
    start_time: float = 0.0
    current_stage: CivilizationStage = CivilizationStage.PRIMITIVE
    stage_progress: float = 0.0
    is_alive: bool = True
    records: List[CivilizationRecord] = field(default_factory=list)
    
    DESTRUCTION_DESCRIPTIONS = {
        DestructionType.HIGH_TEMP: [
            "烈焰吞噬了一切，文明在高温中化为灰烬...",
            "恒星的炙烤让海洋沸腾，生命从此绝迹...",
            "这是一个烈焰的时代，文明在第{}号文明的记忆中终结。"
        ],
        DestructionType.LOW_TEMP: [
            "严寒笼罩大地，一切都被冰封...",
            "漫长的寒冬让文明陷入永恒的沉睡...",
            "这是一个寒冷的时代，第{}号文明在冰雪中消逝。"
        ],
        DestructionType.EXPLOSION: [
            "恒星的爆发照亮了整个星系，文明在光芒中消散...",
            "超新星爆发的冲击波摧毁了一切...",
            "第{}号文明见证了恒星的壮丽死亡，却也付出了自己的代价。"
        ],
        DestructionType.FRAGMENT_IMPACT: [
            "来自天空的惩罚，碎片撞击带来了毁灭...",
            "天崩地裂，一切都在撞击中化为乌有...",
            "第{}号文明未能逃过这场来自宇宙的灾难。"
        ],
        DestructionType.STAR_EATEN: [
            "恒星的引力最终吞噬了行星...",
            "在引力的漩涡中，文明与行星一同坠入恒星...",
            "第{}号文明成为了恒星的一部分。"
        ],
        DestructionType.OBSERVER_CLOSED: [
            "观察者关闭了这个世界...",
            "宇宙的实验结束了...",
            "第{}号文明的历程被观察者记录。"
        ],
        DestructionType.ESCAPED: [
            "文明终于掌握了星际航行的技术，飞向了新的家园！",
            "在千万次轮回后，第{}号文明终于成功了！",
            "这是一个伟大的时代，第{}号文明成为了星际文明！"
        ]
    }
    
    def update(self, dt: float, temperature: float, current_time: float = 0):
        if not self.is_alive:
            return None
        
        # 放宽温度条件，让文明存活更久
        if temperature > 150:  # 提高到150度
            return self.destroy(DestructionType.HIGH_TEMP, current_time)
        elif temperature < -80:  # 降低到-80度
            return self.destroy(DestructionType.LOW_TEMP, current_time)
        
        # Progress through stages
        self.stage_progress += dt
        current_duration = STAGE_DURATIONS[self.current_stage]
        
        if self.stage_progress >= current_duration:
            self.stage_progress = 0
            stages = list(CivilizationStage)
            current_index = stages.index(self.current_stage)
            if current_index < len(stages) - 1:
                self.current_stage = stages[current_index + 1]
            else:
                # Reached interstellar stage, civilization escapes!
                return self.destroy(DestructionType.ESCAPED, current_time)
        
        return None
    
    def destroy(self, destruction_type: DestructionType, current_time: float = 0) -> CivilizationRecord:
        from random import choice
        
        duration = current_time - self.start_time
        
        descriptions = self.DESTRUCTION_DESCRIPTIONS.get(destruction_type, ["文明终结了..."])
        description = choice(descriptions)
        if "{}" in description:
            description = description.format(self.id)
        
        record = CivilizationRecord(
            id=self.id,
            destruction_type=destruction_type,
            duration=duration,
            final_stage=self.current_stage,
            description=description
        )
        
        self.records.append(record)
        self.is_alive = False
        
        return record
    
    def rebirth(self, current_time: float):
        self.id += 1
        self.start_time = current_time
        self.current_stage = CivilizationStage.PRIMITIVE
        self.stage_progress = 0.0
        self.is_alive = True
    
    def save_records(self, filepath: str):
        data = []
        for record in self.records:
            data.append({
                'id': record.id,
                'destruction_type': record.destruction_type.name,
                'duration': record.duration,
                'final_stage': record.final_stage.value,
                'description': record.description
            })
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_records(self, filepath: str):
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.records = []
            for item in data:
                record = CivilizationRecord(
                    id=item['id'],
                    destruction_type=DestructionType[item['destruction_type']],
                    duration=item['duration'],
                    final_stage=CivilizationStage(item['final_stage']),
                    description=item.get('description', '')
                )
                self.records.append(record)
            
            if self.records:
                self.id = self.records[-1].id
