---
id: note_course_os_virtual_memory
title: Paging and virtual address translation
graph: cs
course_code: CSX19
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: logical_physical_addresses, w: 0.15}
  - {skill: paging, w: 0.30}
  - {skill: tlb, w: 0.20}
  - {skill: demand_paging, w: 0.20}
  - {skill: page_table_structures, w: 0.15}
sources:
  - title: Paging
    url: https://en.wikipedia.org/wiki/Paging
    licence: CC BY-SA 4.0
  - title: Translation lookaside buffer
    url: https://en.wikipedia.org/wiki/Translation_lookaside_buffer
    licence: CC BY-SA 4.0
---

Virtual addresses let each process work with its own view of memory. With paging, virtual memory is divided into equal-sized pages, and physical memory is divided into frames of the same size. For a page size of 2^p bytes, the bottom p bits of a byte address are the offset inside the page. The rest form the virtual page number. Translation replaces the virtual page number with a physical frame number and carries the offset across unchanged.

## Separate the lookups from the exceptions

A page table entry can identify a frame and record permissions, presence, and other state. A multi-level page table divides the virtual page number into indices for successive levels. It can save space because large, unused regions need no lower-level table. A lookup still has to resolve the mapping for each accessed address.

A translation lookaside buffer (TLB) caches recent address mappings. With a TLB hit, the processor can normally translate without consulting the in-memory page table again. A TLB miss says the mapping is absent from the translation cache. The processor or operating system can still find a valid, resident page through the page table and continue. A page fault transfers control to the operating system. On a valid demand-paged access, it can make the missing page resident and resume the instruction. A fault can also reflect a permission violation or invalid address, which the operating system handles differently.

If no free frame is available when a valid page is brought in, the operating system can choose a victim. A dirty victim may require preserving changed data before reusing its frame. A clean page with an existing backing copy can often be discarded without a write. These costs help explain why a low fault rate can matter as much as the cost of a successful lookup.

## Worked example

Use 4 KiB pages and the virtual byte address 0x12345. A 4 KiB page has 4,096 bytes, so the offset is 12 bits, or three hexadecimal digits. The virtual page number is 0x12 and the offset is 0x345. Suppose the page table gives page 0x12 a resident physical frame numbered 0x07. The physical byte address is 0x7345, formed by multiplying 0x07 by 0x1000 and adding 0x345.

If the first access misses in the TLB and the page table entry is resident and permitted, the access can complete after the lookup. Repeating the access can hit in the TLB. If the entry later becomes nonresident, a valid access can fault even though the offset and virtual page number are unchanged.

## Check yourself

With the same page size, what changes when the virtual address increments from 0x12FFF to 0x13000? The offset wraps to zero and the virtual page number advances from 0x12 to 0x13. The next physical frame requires its own mapping.
