import array
import lief

SIZE = 0x100000    # 1 MiB resource section
TABLES = 32768     # tables that entries point to: the first half

words = array.array("I", bytes(SIZE))
for block in range(SIZE // 16):
    target = block % TABLES * 16
    words[4 * block + 1] = 0x80000000 | target   # entry: table at target
    words[4 * block + 3] = 0xFFFF0000            # header: 65,535 entries

pe = lief.PE.parse("tiny.exe")
section = lief.PE.Section(".rsrc")
section.content = memoryview(words.tobytes())
section.characteristics = 0x40000040             # readable data
section = pe.add_section(section)

directory = pe.data_directory(lief.PE.DataDirectory.TYPES.RESOURCE_TABLE)
directory.rva = section.virtual_address
directory.size = SIZE
pe.write("tables.exe")
