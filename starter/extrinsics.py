"""CP4 · Chẩn đoán lệch khi đứng yên (slide 37–39, 52).

Khi robot đứng yên, độ trễ thời gian không gây lệch, nên mọi lệch giữa LiDAR và camera ở đoạn S0 đều do
sai số lắp đặt. Từ dữ liệu chỉ đo được ᶜT_L, nên lab quy ước coi ᴮT_C là đúng và sửa ᴮT_L (docs/FRAMES.md):
    ᴮT_L_mới = make_T(rot_z(theta) @ R_cũ, t_cũ + (0, d, 0))
"""
from __future__ import annotations

import numpy as np

from lib.poles import scan_centers

from . import camera, frames


def pole_residuals(log, calib: dict, segment: str = "S0") -> dict:
    """Độ lệch pixel giữa tâm cọc từ LiDAR (đã chiếu lên ảnh) và vị trí cọc camera phát hiện, trung bình theo từng cọc.

    Các bước:
      1. Lấy tâm cọc trong {L} (lib.poles.scan_centers) ở các vòng quét có scan_stamp thuộc đoạn;
         lấy trung bình theo từng cọc.
      2. Lấy (u, v) của camera có t_meas thuộc đoạn; lấy trung bình theo từng cọc.
      3. Đưa tâm LiDAR sang {C} bằng frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"]).
      4. Chiếu lên ảnh bằng camera.project.
    Chỉ giữ các cọc có ở cả hai nguồn.

    Trả dict các mảng (theo pole_id tăng dần): pole_id, Z (độ sâu trong {C}, m), du, dv (px, LiDAR − camera),
    c_L (n, 3) tâm trung bình trong {L}, uv_cam (n, 2).
    """
    t0, t1 = log.segment(segment)
    centers = scan_centers(log.lidar, calib["pole_radius"])
    scan_t = log.lidar["scan_stamp"][centers["scan_id"]]
    m_lid = (scan_t >= t0) & (scan_t <= t1)
    m_cam = (log.camera["t_meas"] >= t0) & (log.camera["t_meas"] <= t1)

    pole_ids = np.intersect1d(
        np.unique(centers["pole_id"][m_lid]),
        np.unique(log.camera["pole_id"][m_cam]),
    )
    c_L = np.array([
        centers["c_L"][m_lid & (centers["pole_id"] == pid)].mean(axis=0)
        for pid in pole_ids
    ], dtype=float)
    uv_cam = np.array([
        [
            log.camera["u"][m_cam & (log.camera["pole_id"] == pid)].mean(),
            log.camera["v"][m_cam & (log.camera["pole_id"] == pid)].mean(),
        ]
        for pid in pole_ids
    ], dtype=float)

    T_C_L = frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"])
    c_C = frames.transform(T_C_L, c_L)
    uv_lid, _ = camera.project(calib["K"], c_C)
    return {
        "pole_id": pole_ids,
        "Z": c_C[:, 2],
        "du": uv_lid[:, 0] - uv_cam[:, 0],
        "dv": uv_lid[:, 1] - uv_cam[:, 1],
        "c_L": c_L,
        "uv_cam": uv_cam,
    }


def classify_offset(Z, du, f: float) -> dict:
    """Phép thử slide 38: fit du = a + b/Z (bình phương tối thiểu).

    Lệch xoay θ cho Δu ≈ f·tanθ không đổi theo khoảng cách (số hạng a); lệch tịnh tiến d cho Δu ≈ f·d/Z (số hạng b).
    Trả {"a_px", "b_px_m", "theta_deg" = degrees(atan(a/f)), "d_m" = b/f,
         "kind": "rotation" nếu |d| < 0,01 m, "translation" nếu |a| < 1 px, ngược lại "both"}.
    Cần ít nhất 2 khoảng cách khác nhau; ít hơn thì ném ValueError.
    """
    Z_arr = np.asarray(Z, dtype=float)
    du_arr = np.asarray(du, dtype=float)
    if np.unique(Z_arr).size < 2:
        raise ValueError("classify_offset cần ít nhất 2 khoảng cách Z khác nhau")
    A = np.column_stack([np.ones_like(Z_arr), 1.0 / Z_arr])
    (a, b), *_ = np.linalg.lstsq(A, du_arr, rcond=None)
    theta_deg = float(np.degrees(np.arctan(a / float(f))))
    d_m = float(b / float(f))
    if abs(d_m) < 0.01:
        kind = "rotation"
    elif abs(a) < 1.0:
        kind = "translation"
    else:
        kind = "both"
    return {
        "a_px": float(a),
        "b_px_m": float(b),
        "theta_deg": theta_deg,
        "d_m": d_m,
        "kind": kind,
    }


def _apply_extrinsics(calib: dict, theta_deg: float, d_m: float) -> dict:
    """Tạo bản sao calib với ᴮT_L đã hiệu chỉnh theo (theta_deg, d_m)."""
    new_calib = dict(calib)
    T_old = np.asarray(calib["T_B_L"], dtype=float)
    R_new = frames.rot_z(np.radians(theta_deg)) @ T_old[:3, :3]
    t_new = T_old[:3, 3] + np.array([0.0, d_m, 0.0])
    new_calib["T_B_L"] = frames.make_T(R_new, t_new)
    return new_calib


def refine_extrinsics(log, calib: dict, init: dict | None = None,
                      span_deg: float = 0.3, span_m: float = 0.03) -> tuple[dict, dict]:
    """Ước lượng (theta, d) bằng quét lưới, cực tiểu RMS pixel trên đoạn S0.

    init: kết quả classify_offset (dùng theta_deg, d_m làm tâm lưới); None thì tự gọi pole_residuals + classify_offset.
    Lưới thô: theta trong [theta_init − span_deg, theta_init + span_deg], d trong [d_init − span_m, d_init + span_m],
    mỗi chiều 31 điểm. Sau đó quét lưới mịn 31×31 quanh điểm tốt nhất, với bước bằng 1/10 bước của lưới thô.
    Trả (calib_mới, info) với calib_mới là bản sao calib có T_B_L đã sửa theo quy ước đầu tệp,
    info = {"theta_deg", "d_m", "rms_before_px", "rms_after_px"}.
    """
    r0 = pole_residuals(log, calib, "S0")
    c_L, uv_cam = r0["c_L"], r0["uv_cam"]
    rms_before = float(np.sqrt(np.mean(r0["du"] ** 2 + r0["dv"] ** 2)))
    if init is None:
        init = classify_offset(r0["Z"], r0["du"], float(calib["K"][0, 0]))

    def _search(th_grid: np.ndarray, d_grid: np.ndarray) -> tuple[float, float, float]:
        best = (float("inf"), float(th_grid[0]), float(d_grid[0]))
        for th in th_grid:
            for d in d_grid:
                cand = _apply_extrinsics(calib, float(th), float(d))
                T_C_L = frames.lidar_to_camera_T(cand["T_B_L"], cand["T_B_C"])
                uv_hat, _ = camera.project(cand["K"], frames.transform(T_C_L, c_L))
                rms = camera.reprojection_rmse(uv_cam, uv_hat)
                if rms < best[0]:
                    best = (rms, float(th), float(d))
        return best[1], best[2], best[0]

    th0, d0 = float(init["theta_deg"]), float(init["d_m"])
    th_c, d_c, _ = _search(
        np.linspace(th0 - span_deg, th0 + span_deg, 31),
        np.linspace(d0 - span_m, d0 + span_m, 31),
    )
    th_best, d_best, rms_after = _search(
        np.linspace(th_c - 0.1 * span_deg, th_c + 0.1 * span_deg, 31),
        np.linspace(d_c - 0.1 * span_m, d_c + 0.1 * span_m, 31),
    )
    return _apply_extrinsics(calib, th_best, d_best), {
        "theta_deg": th_best,
        "d_m": d_best,
        "rms_before_px": rms_before,
        "rms_after_px": rms_after,
    }
