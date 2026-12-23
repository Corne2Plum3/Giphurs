#!/usr/bin/env python3
'''
Insert "SC" into the PostScript names of small caps (SC) font binaries.

pyftfeatfreeze's renaming options (-S/-U/-R) also rewrite the family name
(nameID 1/16), which breaks Google Fonts family name compliance ("GiphursSC"
is CamelCased and contains an abbreviation). They also miss the per-instance
name records referenced by fvar postScriptNameID, which makes fontspector's
opentype/varfont/valid_default_instance_nameids check fail.

This script leaves the family (1/16), subfamily (2/17) and full (4) names
untouched and only updates:
  - nameID 6 (PostScript name) and nameID 20
  - the name records referenced by fvar instances' postScriptNameID

Usage:
    python3 fix_sc_names.py font1.ttf font2.ttf ...
'''

import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from logger import configure_logging

SC_SUFFIX: str = 'SC'

logger = configure_logging()

def add_sc_suffix(ps_name: str, family_no_space: str) -> str:
    '''Insert the SC suffix after the family prefix of a PostScript name.'''
    if ps_name.startswith(family_no_space + SC_SUFFIX):
        return ps_name  # already suffixed
    if ps_name.startswith(family_no_space):
        return family_no_space + SC_SUFFIX + ps_name[len(family_no_space):]
    return ps_name


def fix_sc_names(font_path: Path) -> int:
    '''
    Update the PostScript names of a single SC font binary, in place.
    Args:
        font_path: path to the font file
    Returns:
        int: `0` if success, non-zero otherwise.
    '''
    font = TTFont(font_path)
    try:
        name_table = font['name']

        # Canonical family name, without spaces (same logic as pyftfeatfreeze).
        family_record = name_table.getName(16, 3, 1) or name_table.getName(1, 3, 1)
        if family_record is None:
            logger.error(f'No family name found in "{font_path}"')
            return 1
        family_no_space: str = family_record.toStr().replace(' ', '')

        # Collect every nameID that holds a PostScript name:
        # nameID 6/20 themselves + the postScriptNameID of each fvar instance.
        ps_name_ids: set[int] = {6, 20}
        if 'fvar' in font:
            for instance in font['fvar'].instances:
                ps_id: int = instance.postscriptNameID
                if ps_id and ps_id != 6:
                    ps_name_ids.add(ps_id)

        changed: int = 0
        for record in name_table.names:
            if record.nameID not in ps_name_ids:
                continue
            old: str = record.toStr()
            new: str = add_sc_suffix(old, family_no_space)
            if new != old:
                record.string = new
                changed += 1

        if changed == 0:
            logger.error(f'No PostScript name updated in "{font_path}".')
            return 1

        font.save(font_path)
        logger.info(f'"{font_path}": {changed} PostScript name record(s) updated.')
        return 0
    finally:
        font.close()


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    error_count: int = 0
    for arg in sys.argv[1:]:
        if fix_sc_names(Path(arg)) != 0:
            error_count += 1
    return error_count


if __name__ == '__main__':
    sys.exit(main())
