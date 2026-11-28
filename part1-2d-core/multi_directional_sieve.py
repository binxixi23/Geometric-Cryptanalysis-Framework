import math
import random
import time
import tracemalloc

class MultiDirectionalGeometricSolver:
    """
    Bộ giải phân tích thừa số nguyên tố kết hợp:
    1. Phương trình Pythagoras Fermat: x^2 - N = y^2
    2. Sàng đa hướng (8 hệ cơ số nguyên tố) để loại bỏ 99.6% điểm nhiễu
    3. Chia nhỏ không gian theo luồng (Streaming Chunking) chống tràn RAM
    4. Khóa cận giới hạn bằng bit rò rỉ kênh kề (DFA Leaked Bits)
    """
    def __init__(self, directions=(3, 5, 7, 11, 13, 17, 19, 23)):
        self.directions = directions
        # Tiền tính toán tập số chính phương (Quadratic Residues) cho từng hướng
        self.valid_residues = {}
        for m in self.directions:
            self.valid_residues[m] = set((y * y) % m for y in range(m))

    def _build_directional_masks(self, N):
        """Xác định các giá trị x (mod m) hợp lệ ở tất cả các hướng nhìn"""
        allowed_x_mod = {}
        for m in self.directions:
            n_mod = N % m
            valid_x = set()
            for x_r in range(m):
                # Điều kiện bắt buộc: (x^2 - N) mod m phải là số chính phương mod m
                if (x_r * x_r - n_mod) % m in self.valid_residues[m]:
                    valid_x.add(x_r)
            allowed_x_mod[m] = valid_x
        return allowed_x_mod

    def solve(self, N, known_y_upper_bound=None, chunk_size=500000, max_chunks=200):
        """
        Tìm thừa số nguyên tố (p, q) của N với bộ nhớ RAM cố định.
        """
        if N % 2 == 0:
            return 2, N // 2, {"chunks_scanned": 0, "candidates_checked": 1}

        # Cận dưới tuyệt đối từ Bất đẳng thức AM-GM: x >= ceil(sqrt(N))
        x_start = math.isqrt(N)
        if x_start * x_start < N:
            x_start += 1

        # Cận trên từ giới hạn bit rò rỉ (nếu có), ngược lại giới hạn theo max_chunks
        if known_y_upper_bound is not None:
            x_end = math.isqrt(N + known_y_upper_bound**2) + 1
        else:
            x_end = x_start + (chunk_size * max_chunks)

        allowed_x_mod = self._build_directional_masks(N)
        dirs = self.directions
        masks = [allowed_x_mod[m] for m in dirs]

        candidates_checked = 0
        chunks_scanned = 0

        # Chia nhỏ không gian thành từng mảnh (Divide & Conquer Streaming) để không bao giờ tràn RAM
        for chunk_start in range(x_start, x_end, chunk_size):
            chunks_scanned += 1
            chunk_end = min(chunk_start + chunk_size, x_end)

            for x in range(chunk_start, chunk_end):
                # Lọc nhanh qua "8 hướng đồng dư" trước khi tính căn bậc hai
                passed_all_directions = True
                for i in range(len(dirs)):
                    if (x % dirs[i]) not in masks[i]:
                        passed_all_directions = False
                        break

                if not passed_all_directions:
                    continue

                candidates_checked += 1
                y_sq = x * x - N
                y = math.isqrt(y_sq)
                if y * y == y_sq:
                    p = x + y
                    q = x - y
                    return p, q, {
                        "status": "SOLVED",
                        "chunks_scanned": chunks_scanned,
                        "candidates_checked": candidates_checked
                    }

        return None, None, {
            "status": "BOUND_EXCEEDED",
            "chunks_scanned": chunks_scanned,
            "candidates_checked": candidates_checked
        }

# =====================================================================
# BỘ ĐO HIỆU NĂNG TỰ ĐỘNG (REPRODUCIBLE BENCHMARK SUITE)
# =====================================================================
def generate_semi_prime(bit_length, gap_bits, seed):
    """Sinh số bán nguyên tố N = p * q có khoảng cách |p - q| kiểm soát được"""
    rng = random.Random(seed)
    half_bits = bit_length // 2
    base = rng.getrandbits(half_bits) | (1 << (half_bits - 1)) | 1

    def next_prime(n):
        if n % 2 == 0:
            n += 1
        while True:
            if pow(2, n - 1, n) == 1 and all(n % d != 0 for d in range(3, min(1000, math.isqrt(n) + 1), 2)):
                return n
            n += 2

    p = next_prime(base)
    offset = rng.getrandbits(gap_bits) | (1 << (gap_bits - 1))
    q = next_prime(p + offset)
    return p * q, p, q

if __name__ == "__main__":
    solver = MultiDirectionalGeometricSolver()

    # Các kịch bản kiểm thử chuẩn (từ khóa gần nhau đến khóa lệch xa có DFA hỗ trợ)
    test_cases = [
        {"name": "32-bit (Khoảng cách hẹp)", "bits": 32, "gap": 10, "dfa_leak": None, "seed": 101},
        {"name": "48-bit (Khoảng cách trung bình)", "bits": 48, "gap": 16, "dfa_leak": None, "seed": 202},
        {"name": "64-bit (Lệch xa + DFA chặn biên)", "bits": 64, "gap": 24, "dfa_leak": 24, "seed": 303},
        {"name": "96-bit (Lệch xa + DFA chặn biên)", "bits": 96, "gap": 36, "dfa_leak": 22, "seed": 404},
    ]

    print("| Kịch bản kiểm thử | Kích thước N | Trạng thái | Thời gian (giây) | Đỉnh RAM (KB) | Số điểm qua sàng |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: |")

    for tc in test_cases:
        N, true_p, true_q = generate_semi_prime(tc["bits"], tc["gap"], tc["seed"])
        
        # Nếu có rò rỉ DFA, khóa chặt cận trên y quanh giá trị thực tế
        y_bound = None
        if tc["dfa_leak"] is not None:
            true_y = abs(true_p - true_q) // 2
            y_bound = true_y + (1 << tc["dfa_leak"])

        tracemalloc.start()
        t0 = time.perf_counter()
        p, q, stats = solver.solve(N, known_y_upper_bound=y_bound)
        elapsed = time.perf_counter() - t0
        _, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        verified = (p is not None and p * q == N)
        status_str = "THÀNH CÔNG" if verified else "VƯỢT NGƯỠNG"
        print(f"| {tc['name']} | {N.bit_length()}-bit | {status_str} | {elapsed:.4f}s | {peak_mem / 1024:.1f} KB | {stats['candidates_checked']:,} |")
