---
id: note_course_architecture_cache
title: Cache addresses and access time
graph: cs
course_code: CSX16
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: cache_basics, w: 0.20}
  - {skill: cache_mapping, w: 0.25}
  - {skill: cache_replacement, w: 0.15}
  - {skill: cache_write_policy, w: 0.15}
  - {skill: amat, w: 0.25}
sources:
  - title: CPU cache
    url: https://en.wikipedia.org/wiki/CPU_cache
    licence: CC BY-SA 4.0
  - title: Cache replacement policies
    url: https://en.wikipedia.org/wiki/Cache_replacement_policies
    licence: CC BY-SA 4.0
---

A cache holds copies of recently accessed memory blocks. A block is the unit transferred into the cache. An access hits when its block is already present and valid. Spatial locality makes neighboring bytes useful, while temporal locality makes reuse of a block likely. A larger block can fetch useful neighbors, but it can also take longer to fetch and leave room for fewer distinct blocks.

## Determine the set, tag, and offset

Assume byte addressing and power-of-two cache parameters. The bottom bits select a byte inside a block. The next bits select a set. A cache with capacity C bytes, block size B bytes and associativity A has C / (B × A) sets, excluding metadata from capacity. The remaining high bits form the tag. A tag match in a valid way of the selected set establishes a hit. A direct-mapped cache has one way per set, so competing blocks mapped to the same set must replace each other. A fully associative cache has one set.

For an associative set that is already full, a replacement policy selects the evicted way. Least recently used (LRU) evicts the one accessed least recently. FIFO instead evicts the earliest inserted, even if that entry was just used. On stores, write-through sends updates to the next level as writes occur. Write-back marks a modified line dirty and sends the changed contents later, normally when a dirty line is evicted. The choice to allocate a cache block on a store miss is an independent policy.

## Worked example

Take a 4 KiB cache with four ways, 32-byte blocks, and 32-bit addresses. Compute 4,096 / (32 × 4) = 32 sets. The offset takes five bits and the index also takes five bits, leaving 22 tag bits. Address 0x124C is in memory block number 146, because floor(0x124C / 32) = 146. The set is 146 mod 32 = 18. The tag is floor(146 / 32) = 4, and the byte offset is 12.

For a one-level cache with hit time 1 ns and an extra miss penalty of 40 ns, a 5% miss rate gives average memory access time 1 + 0.05 × 40 = 3 ns. A design with a 2 ns hit time and 3% misses gives 3.2 ns at the same penalty. The improvement in hit rate is too small to offset the slower hit path.

## Check yourself

What changes if the first cache becomes two-way, keeping capacity and block size fixed? It now has 64 sets. The index uses six bits, the offset still uses five and the tag uses 21 bits. A replacement policy can choose between two ways within each set.
