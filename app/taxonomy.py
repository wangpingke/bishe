from typing import List
from .schemas import TaxonomyItem, Taxonomy


def default_taxonomy(subject: str | None = None) -> Taxonomy:
    categories: List[TaxonomyItem] = [
        TaxonomyItem(name="知识点", description="概念/性质/结论", highlight=False),
        TaxonomyItem(name="例题", description="题干/步骤/结论", highlight=False),
        TaxonomyItem(name="公式与定理", description="表达式/适用条件", highlight=False),
        TaxonomyItem(name="方法技巧", description="解题套路/通用步骤", highlight=False),
        TaxonomyItem(name="易错点", description="常见错误与原因", highlight=True),
        TaxonomyItem(name="概念辨析", description="相近概念对比", highlight=False),
        TaxonomyItem(name="课后题", description="作业或练习题索引", highlight=False),
        TaxonomyItem(name="术语表", description="术语→简明定义", highlight=False),
    ]
    return Taxonomy(subject=subject, categories=categories)
