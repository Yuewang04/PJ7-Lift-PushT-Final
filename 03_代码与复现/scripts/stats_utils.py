"""统计工具: Wilson 置信区间、McNemar 精确配对检验、多种子聚合。

闭环 rollout 在同一批固定初态上跑, 是**配对设计**, 用独立比例检验不合适;
McNemar 只看两种方法结论不一致的 episode, 更适合本课程的成功率对照。
"""
import math


def wilson_ci(k, n, z=1.96):
    """二项比例的 Wilson 95% 区间 (小样本 / 0% 或 100% 时仍可用)。"""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exact(success_a, success_b):
    """两组在同一批 episode 上的成功率配对检验。

    success_a/b: 等长的 0/1 序列 (同一 seed 对应同一初态)。
    返回不一致对数 (b,c)、精确双侧 p 值。
    """
    assert len(success_a) == len(success_b)
    b = sum(1 for x, y in zip(success_a, success_b) if x and not y)  # 仅 A 成功
    c = sum(1 for x, y in zip(success_a, success_b) if y and not x)  # 仅 B 成功
    n = b + c
    if n == 0:
        return dict(only_a=b, only_b=c, n_discordant=0, p_value=1.0)
    k = min(b, c)
    p = min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n))
    return dict(only_a=b, only_b=c, n_discordant=n, p_value=round(p, 6))


def rate_with_ci(rows, key="success"):
    k = sum(int(r[key]) for r in rows)
    n = len(rows)
    lo, hi = wilson_ci(k, n)
    return dict(k=k, n=n, rate=k / n, ci95=[round(lo, 4), round(hi, 4)])


def aggregate_seeds(per_seed_rates):
    xs = [float(x) for x in per_seed_rates]
    return dict(mean=round(float(sum(xs) / len(xs)), 4),
                std=round(float((sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) ** 0.5), 4),
                min=round(min(xs), 4), max=round(max(xs), 4), n_seeds=len(xs))
