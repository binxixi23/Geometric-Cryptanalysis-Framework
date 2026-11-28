import math
import time
import numpy as np

# =====================================================================
# PHẦN 1: KHÓA HAI ĐIỂM TỚI HẠN TRONG MẬT MÃ (MEET-IN-THE-MIDDLE)
# =====================================================================
def meet_in_the_middle_circle_attack(generator_g, target_endpoint_h, circle_prime_p):
    """
    Giải bài toán logarit rời rạc g^x ≡ h (mod p) bằng cách:
    - Khóa điểm đầu (g^0 = 1) tiến tới vòng tròn ở giữa (Baby-step)
    - Khóa điểm cuối (h) đi ngược về vòng tròn ở giữa (Giant-step)
    - Hai nhánh gặp nhau tại rìa vòng tròn để chốt nghiệm x trong thời gian O(sqrt(p)).
    """
    m = math.isqrt(circle_prime_p) + 1

    # Bước 1: Từ điểm đầu tiến vào vòng tròn (lưu bảng tọa độ nửa đầu)
    baby_steps = {}
    current = 1
    for j in range(m):
        baby_steps[current] = j
        current = (current * generator_g) % circle_prime_p

    # Tính bước nhảy ngược g^(-m) mod p
    factor = pow(generator_g, -m, circle_prime_p)

    # Bước 2: Từ điểm tới hạn cuối (h) đi ngược về vòng tròn
    gamma = target_endpoint_h
    for i in range(m):
        if gamma in baby_steps:
            # Hai nhánh đã chạm mặt nhau tại rìa vòng tròn!
            secret_x = i * m + baby_steps[gamma]
            return secret_x, {"steps_taken": i + m, "status": "BOUNDARY_BRIDGE_CONNECTED"}
        gamma = (gamma * factor) % circle_prime_p

    return None, {"status": "DISCONNECTED"}

# =====================================================================
# PHẦN 2: KHÓA AN TOÀN HAI ĐẦU CHO ROBOT (BOUNDARY FAIL-SAFE GUARD)
# =====================================================================
class BoundaryFailSafeBridge:
    """
    Đảm bảo tín hiệu đi từ Điểm chết 1 (Cảm biến) qua Vòng tròn xử lý
    phải bảo toàn bất biến hình học để khớp đúng Điểm chết 2 (Động cơ/Rơ-le).
    """
    def __init__(self, expected_energy_budget=10.0, tolerance=0.05):
        self.expected_energy = expected_energy_budget
        self.tolerance = tolerance

    def transmit_across_circle(self, start_boundary_vec, circle_transform_matrix, attack_noise_vec=None):
        u_start = np.asarray(start_boundary_vec, dtype=np.float64)
        
        # Dữ liệu đi qua các nếp gấp biến đổi bên trong vòng tròn
        v_exit = np.dot(circle_transform_matrix, u_start)
        
        # Nếu có tác động 'tia sét đỏ' từ bên ngoài chích nhiễu vào vòng tròn
        if attack_noise_vec is not None:
            v_exit = v_exit + np.asarray(attack_noise_vec, dtype=np.float64)

        # Kiểm tra điều kiện khớp Điểm tới hạn cuối (Bảo toàn chuẩn năng lượng L2)
        exit_energy = np.linalg.norm(v_exit) ** 2
        energy_drift = abs(exit_energy - self.expected_energy) / self.expected_energy

        if energy_drift <= self.tolerance:
            return {
                "actuator_lock": "UNLOCKED (VALID COMMAND)",
                "exit_energy": round(float(exit_energy), 4),
                "drift_percent": round(float(energy_drift * 100), 2),
                "verdict": "TRAJECTORY_MATCHED_ENDPOINT"
            }
        else:
            # Bất kỳ sai lệch nào đều làm tín hiệu trượt khỏi điểm tới hạn cuối -> Tự ngắt!
            return {
                "actuator_lock": "FAIL_SAFE_LOCKED (EMERGENCY HALT)",
                "exit_energy": round(float(exit_energy), 4),
                "drift_percent": round(float(energy_drift * 100), 2),
                "verdict": "MISSED_CRITICAL_ENDPOINT"
            }

# =====================================================================
# CHẠY KIỂM THỬ CẢ HAI CƠ CHẾ
# =====================================================================
if __name__ == "__main__":
    print("=== 1. KIỂM THỬ TẤN CÔNG GẶP NHAU Ở GIỮA (2 ĐIỂM TỚI HẠN) ===")
    p = 1000000007          # Chu vi vòng tròn (số nguyên tố ~1 tỷ)
    g = 5                   # Điểm khởi phát
    bi_mat_that = 847291843 # Bí mật nằm sâu trong vòng tròn
    h = pow(g, bi_mat_that, p) # Điểm tới hạn cuối cùng

    t0 = time.perf_counter()
    tim_duoc, info = meet_in_the_middle_circle_attack(g, h, p)
    dt = time.perf_counter() - t0
    print(f"Bí mật tìm được: {tim_duoc} (Khớp 100%: {tim_duoc == bi_mat_that})")
    print(f"Thời gian chạy: {dt:.4f}s | Chi tiết: {info}\n")

    print("=== 2. KIỂM THỬ KHÓA AN TOÀN HAI ĐẦU CHO ROBOT ===")
    # Điểm chết đầu vào có tổng năng lượng ||u||^2 = 1^2 + 3^2 = 10.0
    diem_dau = [1.0, 3.0]
    # Ma trận quay trực giao bên trong vòng tròn (bảo toàn độ dài vector)
    theta = np.radians(45)
    vong_tron_xu_ly = np.array([[np.cos(theta), -np.sin(theta)],
                                [np.sin(theta),  np.cos(theta)]])
    
    bridge = BoundaryFailSafeBridge(expected_energy_budget=10.0, tolerance=0.05)
    
    print("Trường hợp A (Không nhiễu):", bridge.transmit_across_circle(diem_dau, vong_tron_xu_ly))
    print("Trường hợp B (Tia sét đỏ chích nhiễu):", bridge.transmit_across_circle(diem_dau, vong_tron_xu_ly, attack_noise_vec=[0.8, -0.5]))
