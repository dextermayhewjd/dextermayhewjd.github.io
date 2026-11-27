"""
Registry - Python 3.12+ Example: Decorator Registration & Lookup
"""
from collections.abc import Callable

type RewardFn = Callable[[str], float]

REGISTRY: dict[str, RewardFn] = {}


def register(name: str) -> Callable[[RewardFn], RewardFn]:
    def decorator(func: RewardFn) -> RewardFn:
        # 定义阶段若遇到同名扩展，立即报错防止静默覆盖。
        if name in REGISTRY:
            raise ValueError(f"Duplicate registry key: {name}")
        # 只登记函数对象，不包裹 wrapper，原函数本身仍可直接调用。
        REGISTRY[name] = func
        return func

    return decorator


@register("exact")
def exact_match(answer: str) -> float:
    return 1.0 if answer.strip() == "42" else 0.0


@register("non_empty")
def non_empty_score(answer: str) -> float:
    return 0.5 if answer.strip() else 0.0


def score_answer(kind: str, answer: str) -> float:
    # 分发入口只查字典，新增奖励规则时不必修改这个函数。
    scorer = REGISTRY[kind]
    return scorer(answer)


if __name__ == "__main__":
    print(f"Registered: {sorted(REGISTRY)}")
    print(f"exact -> {score_answer('exact', '42')}")
    print(f"non_empty -> {score_answer('non_empty', 'draft')}")
    print(f"same func: {REGISTRY['exact'] is exact_match}, direct={exact_match('42')}")
