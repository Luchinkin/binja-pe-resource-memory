"""Repeat the resource directory walk of Binary Ninja's PE loader on a file, counting only.

Follows the loop in view/pe/peview.cpp at stable/6.0.10905. The list holds one
number per table read, not one item per entry, so the count needs little memory.

    uv run count.py tables.exe [table limit, default 10000]
"""
import struct
import sys
from collections import deque

import lief
import numpy as np

path = sys.argv[1]
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10000

config = lief.PE.ParserConfig()
config.parse_rsrc = False                   # lief would walk the same directory
pe = lief.PE.parse(path, config)
directory = pe.data_directory(lief.PE.DataDirectory.TYPES.RESOURCE_TABLE)
section = pe.section_from_rva(directory.rva)
start = directory.rva - section.virtual_address
size = directory.size
data = bytes(section.content)[start:start + size]


def links(table):
    """Tables that the entries of `table` lead to, and how many entries point outside the section."""
    named, numbered = struct.unpack_from("<HH", data, table + 12)
    entries = named + numbered
    if table + 16 + 8 * entries > size:
        sys.exit(f"table at {table:#x}: its entries run past the section")
    offsets = np.frombuffer(data, "<u4", 2 * entries, table + 16)[1::2]
    tables = offsets[offsets >= 0x80000000] ^ np.uint32(0x80000000)
    inside = tables[tables < size]
    return inside, len(tables) - len(inside)


# The loader's list holds one item per link. Here the tables waiting behind the
# front one are stored as the table whose entries lead to them.
front, position = np.array([0], dtype=np.uint32), 0
behind = deque()
on_list = 1
read = set()
added = warnings = 0

while on_list and len(read) < limit:
    if position == len(front):
        front, position = links(behind.popleft())[0], 0
    table = int(front[position])
    position += 1
    on_list -= 1

    if table in read:
        warnings += 1                       # a copy of a table already read
        continue
    read.add(table)

    inside, outside = links(table)
    warnings += outside                     # entries that point outside the section
    if len(inside):
        behind.append(table)
        on_list += len(inside)
        added += len(inside)

print(f"tables read              {len(read):>13,}")
print(f"items added to the list  {added:>13,}")
print(f"items still on the list  {on_list:>13,}")
print(f"warnings written         {warnings:>13,}")
print(f"stopped by the limit     {'yes' if on_list else 'no':>13}")
