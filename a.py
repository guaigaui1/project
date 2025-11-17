import json
import random
import numpy as np
import matplotlib.pyplot as plt

# 假设 models.py 和 utils.lat_lon 在正确的路径下
# from models import GeostationarySatellite, Beam
# from utils.lat_lon import haversine_distance, move_lat_lon

# 为了使这个脚本独立运行，我们在此重新定义必要的类和函数
# 实际使用时，请确保 'models' 和 'utils.lat_lon' 可以被正确导入
MIN_CAPACITY_MHZ = 40.0 
# (250km 的最小波束，容量最大)
MAX_CAPACITY_MHZ = 150.0 
# (波束半径范围)
MIN_RADIUS_KM = 250.0
MAX_RADIUS_KM = 400.0
class Beam:
    def __init__(self, beam_id, position_lat_lon, radius_km, color):
        self.id = beam_id
        self.position = np.array(position_lat_lon)
        self.radius_km = radius_km
        self.color = color
        self.load = 0.0
        self.connected_users = 0
        self.max_users = 20

    # 为了 JSON 序列化，添加一个 to_dict 方法
    def to_dict(self):
        return {
            "id": self.id,
            "position": self.position.tolist(), # 将 numpy 数组转换为列表
            "radius_km": self.radius_km,
            "total_spectrum_mhz":self.total_spectrum_mhz, 
            "priority_pool_mhz":self.priority_pool_mhz, 
            "normal_pool_mhz":self.normal_pool_mhz, 
            "shared_pool_mhz":self.shared_pool_mhz, 
            # --- 结束新逻辑 ---
            "channel_group_id":self.channel_group_id, 
            "color": self.color.tolist() if isinstance(self.color, np.ndarray) else self.color # 处理颜色，确保可序列化

        }

class GeostationarySatellite:
    def __init__(self, sat_id, num_beams, area_bounds):
        self.id = sat_id
        self.beams = []
        self.generate_random_beams(num_beams, area_bounds)

    def generate_random_beams(self, num_beams, area_bounds):
        fixed_rng = random.Random(51) 
        min_lat, max_lat, min_lon, max_lon = area_bounds
        colors =[1.0, 1.0, 1.0, 1.0]
        num_channel_groups = 7
        for i in range(num_beams):
            pos_lat = fixed_rng.uniform(min_lat, max_lat)
            pos_lon = fixed_rng.uniform(min_lon, max_lon)
            radius_km = fixed_rng.uniform(MIN_RADIUS_KM, MAX_RADIUS_KM) # (250 到 400)
            
            beam = Beam(beam_id=f"B-{i+1}", position_lat_lon=(pos_lat, pos_lon), radius_km=radius_km, color=colors)
            
            # --- 【【【新逻辑：反向容量插值】】】 ---
            
            # 1. 归一化半径 (0.0 = 最小半径, 1.0 = 最大半径)
            normalized_radius = (radius_km - MIN_RADIUS_KM) / (MAX_RADIUS_KM - MIN_RADIUS_KM)
            
            # 2. 计算总容量 (线性反向)
            # (如果 normalized_radius = 0.0 (小波束), capacity = MAX_CAPACITY)
            # (如果 normalized_radius = 1.0 (大波束), capacity = MIN_CAPACITY)
            total_mhz = MAX_CAPACITY_MHZ - (normalized_radius * (MAX_CAPACITY_MHZ - MIN_CAPACITY_MHZ))
            
            # 3. 分配容量到波束
            beam.total_spectrum_mhz = total_mhz
            beam.priority_pool_mhz = total_mhz * 0.2 # 保持 20%
            beam.normal_pool_mhz = total_mhz * 0.5   # 保持 50%
            beam.shared_pool_mhz = total_mhz * 0.3    # 保持 30%
            # --- 结束新逻辑 ---

            beam.channel_group_id = (i % num_channel_groups) + 1
            self.beams.append(beam)

# --- 脚本开始 ---
if __name__ == "__main__":
    # 仿真区域边界 (纬度min, 纬度max, 经度min, 经度max)
    SIM_AREA_BOUNDS = (35, 55, 95, 115) 
    NUM_BEAMS = 200 # 波束数量
    OUTPUT_FILENAME = "beams_data.json"

    print(f"正在生成 {NUM_BEAMS} 个波束...")

    # 创建一个卫星实例，它会自动生成波束
    satellite = GeostationarySatellite(sat_id="SAT-1", num_beams=NUM_BEAMS, area_bounds=SIM_AREA_BOUNDS)

    # 将所有波束转换为字典列表
    beams_data = [beam.to_dict() for beam in satellite.beams]

    # 将数据保存为 JSON 文件
    try:
        with open(OUTPUT_FILENAME, 'w', encoding='utf-8') as f:
            json.dump(beams_data, f, ensure_ascii=False, indent=4)
        print(f"波束数据已成功保存到 '{OUTPUT_FILENAME}'")
    except IOError as e:
        print(f"保存文件时发生错误: {e}")

    # 打印一些示例数据以供检查
    print("\n前3个波束的示例数据:")
    for i, beam in enumerate(beams_data[:3]):
        print(f"波束 {beam['id']}:")
        print(f"  位置 (纬度, 经度): ({beam['position'][0]:.4f}, {beam['position'][1]:.4f})")
        print(f"  半径 (km): {beam['radius_km']:.2f}")
        print(f"  颜色 (RGBA): {beam['color']}")