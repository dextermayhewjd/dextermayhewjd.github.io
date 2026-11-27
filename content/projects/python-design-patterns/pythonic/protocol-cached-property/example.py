"""
Protocol & cached_property - Python 3.12+ Example: Structural Typing & Lazy Caching
"""
from dataclasses import dataclass
from functools import cached_property
from typing import Protocol


class Tokenizer(Protocol):
    # 只约定需要的方法签名，不强迫实现类继承基类。
    def count_tokens(self, text: str) -> int: ...


class WhitespaceTokenizer:
    def count_tokens(self, text: str) -> int:
        return len(text.split())


@dataclass
class PromptSample:
    text: str
    tokenizer: Tokenizer

    @cached_property
    def token_count(self) -> int:
        # 仅首次读取 token_count 时计算一次，结果随后写入实例 __dict__。
        print("computing token_count...")
        return self.tokenizer.count_tokens(self.text)


if __name__ == "__main__":
    sample = PromptSample("hello modern python world", WhitespaceTokenizer())
    print("created sample")
    print(f"first read: {sample.token_count}")
    print(f"second read: {sample.token_count}")
    print(f"cached in __dict__: {'token_count' in sample.__dict__}")
