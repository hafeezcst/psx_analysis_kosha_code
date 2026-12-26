# Tags

## Overview

Tags are qualitative labels attached to stock records after scoring and ranking.
They allow filtering, grouping, and reporting by investment style or risk profile
without altering the numeric composite score.

The tag system follows the same pattern as fund holdings:
- A TSV data file provides the raw tag assignments.
- A loader function reads the file into a dict.
- An annotation function attaches tags to each ranked record.

## Tag vocabulary

The following tags are defined in `src/tags.py:TAG_DEFINITIONS`:

| Tag | Meaning |
|-----|---------|
| `value` | Low P/E relative to sector; potential value play |
| `growth` | High earnings growth or revenue expansion |
| `dividend` | Consistent dividend payer; income-oriented |
| `low-debt` | Debt-to-equity below 0.5; conservative balance sheet |
| `high-roe` | ROE above 25%; strong capital efficiency |
| `kmi30` | Constituent of the PSX KMI 30 Index |

Tags are free-form strings; the vocabulary above is a starting point, not a
closed set. Users may add custom tags in `data/tags.tsv`.

## Data file

`data/tags.tsv` contains one row per ticker-tag assignment.

Header:

`TICKER	TAG` `data/tags.tsv:1`

Sample rows:

`LUCK	value` `data/tags.tsv:2`
`LUCK	kmi30` `data/tags.tsv:3`
`EFERT	high-roe` `data/tags.tsv:4`
`EFERT	dividend` `data/tags.tsv:5`

## Loading and annotation

`def load_tags(path: str = None) -> dict:` `src/tags.py:30`
`def annotate_with_tags(ranked: list, tags: dict = None) -> list:` `src/tags.py:55`

Config points to the file:

`TAGS_FILE = os.path.join(` `config/settings.py:130`
`    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),` `config/settings.py:131`
`    "data",` `config/settings.py:132`
`    "tags.tsv",` `config/settings.py:133`
`)`

## Integration point

Tags are applied in `src/main.py` after fund-holdings annotation and before
report generation:

```python
from src.tags import annotate_with_tags
ranked = annotate_with_tags(ranked)
```

Each record gains a `tags` key containing a list of strings (possibly empty).