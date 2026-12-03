"""Seeded, code-checked prerequisite MCQs for computer systems."""

from __future__ import annotations

from hashlib import sha256

SKILLS = (
    "mips_arithmetic_memory",
    "osi_tcpip_layers",
    "runtime_environment",
    "os_objectives",
    "c_free_and_leaks",
    "ipc",
    "socket_programming",
)
FORMS = ("trace_state", "compute_result", "choose_mechanism", "diagnose_misconception")
_SOURCES = {
    "mips_arithmetic_memory": "kg/cs/cse/courses/CSX16.json#mips_arithmetic_memory",
    "osi_tcpip_layers": "kg/cs/cse/courses/CSX20.json#osi_tcpip_layers; RFC 1122 sections 1.1.3, 3, 4",
    "runtime_environment": "kg/cs/cse/courses/CSX22.json#runtime_environment",
    "os_objectives": "kg/cs/cse/courses/CSX19.json#os_objectives; OSTEP Introduction",
    "c_free_and_leaks": "kg/common/common/courses/CSX02.json#c_free_and_leaks",
    "ipc": "kg/cs/cse/courses/CSX19.json#ipc; POSIX pipe(), mq_receive(), and mmap()",
    "socket_programming": "kg/cs/cse/courses/CSX20.json#socket_programming; POSIX accept() and send()",
}

# Each row is (stem, four distinct options, key index, worked derivation). Fixed
# pins keep the central reasoning reviewable; seed only changes option order.
_ITEMS = {
    "mips_arithmetic_memory": [
        (
            "MIPS has $s0=12 and $s1=5. What value does `sub $t0,$s0,$s1` place in $t0?",
            ["7", "17", "-7", "60"],
            0,
            "`sub rd,rs,rt` computes rs minus rt, so 12−5=7.",
        ),
        (
            "With $t0=9 and $t1=4, evaluate `add $t2,$t0,$t1`.",
            ["13", "5", "36", "9"],
            0,
            "The register operands are read before writing the destination: 9+4=13.",
        ),
        (
            "A word array begins at address 400; each word is 4 bytes. What address is element index 3?",
            ["412", "403", "416", "404"],
            0,
            "Word index 3 is 3×4=12 bytes from the base: 400+12=412.",
        ),
        (
            "`lw $t0,8($s2)` runs with $s2=1000. Which byte address is read?",
            ["1008", "1000", "8", "1032"],
            0,
            "Base plus byte offset gives effective address 1000+8=1008.",
        ),
        (
            "A loop increments its counter with `addi $t0,$t0,1`; starting at 6, what is the value after three executions?",
            ["9", "8", "18", "3"],
            0,
            "Each execution adds one, so 6+1+1+1=9.",
        ),
        (
            "For a store `sw $t1,12($s0)` with $s0=200, which value is written and where?",
            ["$t1 at address 212", "$s0 at address 12", "$t1 at address 200", "212 at address $t1"],
            0,
            "A store writes the source register to base plus offset: address 200+12=212 receives $t1.",
        ),
        (
            "A student writes `add $t0,$t1,4` expecting an immediate operand. Which instruction form expresses that operation?",
            ["`addi $t0,$t1,4`", "`lw $t0,4($t1)`", "`sw $t0,4($t1)`", "`sub $t0,$t1,4`"],
            0,
            "The immediate arithmetic form is `addi`; `lw` and `sw` interpret the number as an address offset.",
        ),
        (
            "A load from address 31 requests one aligned 4-byte word. What is the issue?",
            [
                "The address is not word-aligned",
                "The register file cannot load odd addresses",
                "A word is 31 bytes",
                "Only stores require alignment",
            ],
            0,
            "Four-byte word addresses are multiples of four; 31 mod 4 is 3, so this access is misaligned.",
        ),
    ],
    "osi_tcpip_layers": [
        (
            "A program on one computer writes bytes to a TCP connection bound to localhost. Which TCP/IP layer provides the process-to-process port service?",
            ["Transport", "Internet", "Link", "Application"],
            0,
            "TCP is a transport-layer protocol; its ports identify endpoints within the local host pair.",
        ),
        (
            "A local TCP server receives an ordered byte stream, but the application wants records. Which statement is correct?",
            [
                "The application must define record boundaries",
                "TCP preserves each write as one read",
                "IP adds record boundaries",
                "Ethernet frames define application records",
            ],
            0,
            "TCP provides an ordered byte stream, not message boundaries; framing belongs to the application protocol.",
        ),
        (
            "In a layered localhost request, which layer is responsible for choosing a process endpoint using a port number?",
            ["Transport", "Link", "Internet", "Physical"],
            0,
            "Transport multiplexes application processes with port numbers; link delivery is local-network framing.",
        ),
        (
            "A packet is routed between IP interfaces on the same local machine. Which layer's addressing concept is being used?",
            ["Internet layer IP address", "Transport layer port", "Application layer URL", "Link layer checksum"],
            0,
            "IP addresses identify interfaces at the Internet layer; ports identify transport endpoints.",
        ),
        (
            "A student says an Ethernet frame checksum guarantees that a local TCP application received correct bytes. What is the flaw?",
            [
                "Link checks are hop/local-link scoped; TCP separately checks its segment",
                "Ethernet checksum creates TCP ports",
                "Frames guarantee application records",
                "TCP does not check data",
            ],
            0,
            "A link checksum detects errors on that link; TCP has its own checksum and end-to-end sequencing.",
        ),
        (
            "A local program resolves the name `localhost` before opening a connection. At which layer is name-to-address resolution usually treated in the TCP/IP model?",
            ["Application support", "Link", "Transport", "Physical"],
            0,
            "Name resolution is an application-level service that supplies an address to later IP and transport steps.",
        ),
        (
            "A TCP segment is encapsulated for local delivery. What is the usual nesting order from outermost to innermost?",
            [
                "Link frame → IP packet → TCP segment → application data",
                "TCP segment → link frame → application data → IP packet",
                "IP packet → TCP segment → link frame → application data",
                "Application data → TCP segment → IP packet → link frame",
            ],
            0,
            "Encapsulation adds headers outward: application data is carried by TCP, then IP, then the local link frame.",
        ),
        (
            "A local UDP datagram arrives with its payload intact, but the receiver cannot assume earlier datagrams arrived. Why?",
            [
                "UDP does not provide reliable ordered delivery",
                "IP requires datagrams to be reordered",
                "Ports imply acknowledgements",
                "The link layer retries forever",
            ],
            0,
            "UDP offers datagram transport without TCP's connection, sequencing, acknowledgement, and retransmission service.",
        ),
    ],
    "runtime_environment": [
        (
            "A function calls itself twice before either call returns. Where are the separate local variables normally kept?",
            [
                "In distinct activation records on the stack",
                "In one shared global record",
                "In the instruction cache",
                "In the caller's source code",
            ],
            0,
            "Each active call needs its own activation record, so recursion uses separate stack frames.",
        ),
        (
            "A callee returns. Which storage is normally reclaimed by moving the stack pointer back?",
            ["That call's activation record", "The executable code", "All heap objects", "The caller's frame"],
            0,
            "A returning call releases its stack frame; the caller's active frame remains.",
        ),
        (
            "A local variable is allocated at offset 12 from a frame pointer. The frame pointer is 1000. What address denotes the variable?",
            ["1012", "988", "12", "1000"],
            0,
            "For a positive offset, address=frame pointer+offset=1000+12=1012.",
        ),
        (
            "A procedure needs a value after its caller's stack frame has returned. Which storage choice can outlive that frame?",
            [
                "Heap allocation with a valid owner",
                "A local in the returned frame",
                "A saved return address",
                "A temporary register",
            ],
            0,
            "Heap storage can outlive a call frame, provided its allocation remains valid and is eventually released.",
        ),
        (
            "During nested calls main→f→g, which return address does g use when it returns?",
            [
                "The saved continuation for the call from f to g",
                "main's original entry address",
                "f's local variable address",
                "The heap top",
            ],
            0,
            "Each call saves its own continuation; g returns to the instruction in f after the call to g.",
        ),
        (
            "A stack frame contains parameters, saved registers, and local scalars. Which item is commonly stored there too?",
            [
                "Return address or saved link value",
                "Every dynamically allocated object",
                "The entire program text",
                "All process file contents",
            ],
            0,
            "Calling conventions commonly preserve a return address in the frame or a designated saved location.",
        ),
        (
            "A recursive factorial call reaches n=1 and returns. What happens to the deeper call's locals?",
            [
                "Its frame is popped as control returns to its caller",
                "They overwrite every earlier frame",
                "They move automatically to globals",
                "They remain allocated until process exit",
            ],
            0,
            "Returning unwinds one activation record at a time, preserving the caller's separate state.",
        ),
        (
            "A function returns the address of one of its local stack variables. Why is later dereferencing unsafe?",
            [
                "The variable's frame lifetime ended",
                "Stack addresses cannot be represented",
                "The variable is automatically copied to the heap",
                "Return addresses are read-only",
            ],
            0,
            "After return the frame is no longer live; its former address does not designate a valid local object.",
        ),
    ],
    "os_objectives": [
        (
            "A user edits a file while several programs share one machine. Which OS role best explains controlled sharing?",
            [
                "Manage resources and coordinate access",
                "Translate every source program into hardware",
                "Replace all application decisions",
                "Guarantee every process runs instantly",
            ],
            0,
            "An operating system allocates and coordinates shared resources such as files, memory, and CPU time.",
        ),
        (
            "A process requests a file operation without directly controlling the disk device. What OS objective is illustrated?",
            [
                "Provide a convenient abstraction over hardware",
                "Remove the need for storage devices",
                "Make all files identical",
                "Run only one process",
            ],
            0,
            "The OS presents services such as files while managing the underlying device details.",
        ),
        (
            "Two processes compete for CPU time. Which OS function addresses this situation?",
            ["Scheduling", "Compilation", "Source formatting", "Application rendering"],
            0,
            "CPU scheduling decides which ready process receives processor time.",
        ),
        (
            "A program attempts to access memory outside its permitted region. Which OS responsibility is relevant?",
            ["Protection and isolation", "File naming", "Instruction-set design", "User-interface layout"],
            0,
            "Memory protection limits a process to authorized address regions, helping isolate processes.",
        ),
        (
            "A machine has one printer shared by several jobs. Why does the OS queue requests?",
            [
                "To coordinate access to a limited device",
                "To make the printer execute jobs in parallel",
                "To convert jobs into CPU registers",
                "To eliminate device drivers",
            ],
            0,
            "Queuing serializes or schedules requests to a resource that cannot serve all jobs simultaneously.",
        ),
        (
            "A user expects the same file abstraction across different storage devices. Which OS objective does this support?",
            [
                "Convenience through a consistent interface",
                "Guaranteed zero latency",
                "Eliminating physical storage",
                "Preventing all failures",
            ],
            0,
            "A consistent file interface hides many device-specific details from applications and users.",
        ),
        (
            "A system records which user may read a file. Which broad OS goal is served?",
            [
                "Protection and controlled sharing",
                "Arithmetic acceleration",
                "Network routing only",
                "Source-code optimization",
            ],
            0,
            "Access control supports protection while allowing authorized sharing.",
        ),
        (
            "A system must keep interactive jobs responsive while completing background work. Which mechanism directly helps balance CPU use?",
            [
                "Multiprogramming with scheduling",
                "Giving every job the whole machine permanently",
                "Disabling interrupts",
                "Storing processes in source files",
            ],
            0,
            "Multiprogramming and scheduling let the OS switch among jobs and allocate CPU time to meet service goals.",
        ),
    ],
    "c_free_and_leaks": [
        (
            "In C, `p=malloc(8);` succeeds. The call `free(p);` is followed by `free(p)` again. What is the problem?",
            [
                "The second free is undefined behavior",
                "The second free releases a different allocation",
                "It is required to reclaim the first block",
                "It converts p to null",
            ],
            0,
            "After the first free the allocation is no longer live; freeing it again is undefined behavior.",
        ),
        (
            "A program loses its only pointer to a still-allocated block without freeing it. What results?",
            ["A memory leak", "A dangling pointer only", "Automatic stack unwinding", "A valid free"],
            0,
            "The allocation remains reserved but unreachable, so the program cannot release it: a leak.",
        ),
        (
            "After `free(p)`, which action safely marks this variable as no longer holding the old address?",
            ["`p = NULL;`", "`free(p);` again", "`*p = 0;`", "`p++;`"],
            0,
            "Assigning NULL prevents this pointer variable from retaining the stale address; it does not free other aliases.",
        ),
        (
            "Pointers p and q both refer to one allocated block. After `free(p)`, what is q?",
            ["A dangling pointer", "Automatically NULL", "A fresh allocation", "A pointer to p's stack frame"],
            0,
            "Freeing through p does not change q; q still holds the address of storage whose lifetime ended.",
        ),
        (
            "A function allocates memory and returns its pointer to the caller. Who should eventually free it?",
            [
                "The caller or a clearly assigned owner",
                "The function automatically at return",
                "The operating system after each statement",
                "Any unrelated pointer",
            ],
            0,
            "Heap allocation outlives the function; ownership must specify which code path eventually frees it.",
        ),
        (
            "A loop allocates a buffer on every iteration and overwrites the only pointer without freeing the prior buffer. What is the repeated defect?",
            [
                "Each lost allocation leaks",
                "Each old buffer is freed by assignment",
                "The pointer becomes a stack pointer",
                "The loop creates dangling pointers only",
            ],
            0,
            "Pointer reassignment does not release heap storage; each prior block becomes unreachable and leaked.",
        ),
        (
            "A pointer is checked against NULL before dereference, but it points to already-freed storage. Is the dereference safe?",
            [
                "No; non-NULL does not prove the allocation is live",
                "Yes; any non-NULL pointer is valid",
                "Yes; free preserves the object",
                "No; NULL is the only valid address",
            ],
            0,
            "Validity depends on the object's lifetime. A null check does not extend that lifetime.",
        ),
        (
            "A C routine owns a heap buffer and has two early-return paths. What design best prevents leaks?",
            [
                "Route both paths through cleanup that frees the buffer",
                "Return immediately and rely on pointer loss",
                "Free only on the success path",
                "Call free on a copied integer",
            ],
            0,
            "Every exit after allocation must release the owned block or transfer ownership explicitly.",
        ),
    ],
    "ipc": [
        (
            "Two related local processes need one-way byte flow with a simple read end and write end. Which IPC fits?",
            ["Pipe", "Shared-memory region alone", "Unrelated global variable", "CPU register"],
            0,
            "A pipe exposes a byte stream through read and write ends, commonly for related processes.",
        ),
        (
            "Two local processes repeatedly exchange structured messages and need message boundaries. Which IPC abstraction directly preserves messages?",
            [
                "Message queue",
                "Raw shared bytes without a protocol",
                "A pipe with no framing convention",
                "A process stack",
            ],
            0,
            "A message-passing queue stores discrete messages; raw shared memory or pipes need an agreed format/framing.",
        ),
        (
            "Processes share a memory segment and both update a counter. What additional tool is needed to prevent lost updates?",
            [
                "Synchronization such as a mutex or semaphore",
                "A second copy of the counter",
                "A TCP port",
                "A larger memory page",
            ],
            0,
            "Increment is a read-modify-write sequence; synchronization serializes conflicting updates.",
        ),
        (
            "A producer writes an item to shared memory and signals a semaphore; a consumer waits before reading. What does the signal coordinate?",
            [
                "Readiness/order between the processes",
                "Automatic memory deallocation",
                "Network address translation",
                "The consumer's process identifier",
            ],
            0,
            "The semaphore can make the consumer wait until the producer has published an item.",
        ),
        (
            "A child sends a short result to its parent, and no simultaneous random access is needed. Why is a pipe often suitable?",
            [
                "It provides a simple one-way stream between related processes",
                "It guarantees arbitrary shared-memory transactions",
                "It stores data after both processes exit",
                "It is a CPU scheduling policy",
            ],
            0,
            "A pipe is a simple byte-stream IPC channel; the parent and child can use its read/write ends.",
        ),
        (
            "Two processes need high-volume local data with low copying overhead. Which approach is commonly appropriate?",
            [
                "Shared memory plus explicit synchronization",
                "Repeated command-line arguments",
                "A return address",
                "A file descriptor with no transfer operation",
            ],
            0,
            "Shared memory avoids repeated kernel-mediated copying, but processes must coordinate access themselves.",
        ),
        (
            "A message queue consumer reads one message at a time. What property distinguishes it from an unframed byte stream?",
            [
                "The queue retains message boundaries",
                "The queue guarantees one CPU per message",
                "The queue shares every process variable",
                "The queue removes the need for synchronization",
            ],
            0,
            "Message operations preserve discrete message units; stream reads may return partial or combined bytes.",
        ),
        (
            "A process writes shared data, then another reads too early. What is the core bug?",
            [
                "Missing coordination of access/order",
                "A memory leak",
                "A dangling function return",
                "A TCP retransmission",
            ],
            0,
            "Shared memory supplies common storage but does not itself ensure the producer writes before the consumer reads.",
        ),
    ],
    "socket_programming": [
        (
            "A local client needs a reliable ordered byte stream to a server bound to loopback. Which socket type/protocol pair is standard?",
            ["SOCK_STREAM with TCP", "SOCK_DGRAM with UDP", "SOCK_STREAM with UDP", "SOCK_RAW with TCP"],
            0,
            "A stream socket normally selects TCP, which provides reliable ordered byte-stream transport.",
        ),
        (
            "A localhost UDP receiver gets one datagram. What can it infer about the next datagram?",
            [
                "No delivery or ordering guarantee follows",
                "It must arrive next and intact",
                "TCP retransmits it automatically",
                "The socket becomes connected TCP",
            ],
            0,
            "UDP does not guarantee delivery or ordering; the application must handle those needs if required.",
        ),
        (
            "A server socket is bound and listening on loopback. Which call accepts an incoming TCP connection?",
            ["accept", "sendto", "bind", "listen"],
            0,
            "After bind and listen, accept creates/returns a connected socket for a queued client.",
        ),
        (
            "A TCP server binds to port 5000 on localhost. Which endpoint is restricted by that address choice?",
            [
                "Local loopback interface",
                "Every remote interface",
                "The client's ephemeral port",
                "The Ethernet broadcast domain",
            ],
            0,
            "Binding to loopback makes the listening endpoint local to the host rather than exposed on all interfaces.",
        ),
        (
            "A TCP `send` call reports fewer bytes than requested. What should a robust stream sender do?",
            [
                "Continue sending the unsent suffix",
                "Assume the entire buffer was sent",
                "Switch silently to UDP",
                "Call bind again",
            ],
            0,
            "TCP is a byte stream and send may be partial; advance by the returned count until all bytes are sent.",
        ),
        (
            "A client uses UDP `sendto` on loopback. What does the destination port identify?",
            [
                "The receiving transport endpoint on the local host",
                "A TCP sequence number",
                "The server's process memory address",
                "An Ethernet frame length",
            ],
            0,
            "The destination port demultiplexes the datagram to a receiving UDP socket on that host.",
        ),
        (
            "A TCP client calls connect to a server socket on the same machine. Which statement is accurate?",
            [
                "The connection is local, but TCP still establishes transport state",
                "Loopback bypasses all transport behavior",
                "connect creates a listening server",
                "TCP turns into a message queue",
            ],
            0,
            "Loopback avoids external routing, yet TCP connection setup and stream semantics still apply.",
        ),
        (
            "A receiver wants one application record per TCP read. What must the protocol add?",
            [
                "Explicit framing such as a length prefix or delimiter",
                "A larger socket buffer only",
                "A new IP address per record",
                "A UDP checksum",
            ],
            0,
            "TCP reads return available stream bytes; application framing identifies record boundaries.",
        ),
    ],
}


def _make(seed: int, skill: str, slot: int) -> dict:
    stem, choices, answer_index, explanation = _ITEMS[skill][slot]
    # Deterministic digest-based rotation avoids dependence on Python hash randomization.
    rotation = sha256(f"scale-next-systems-v1:{seed}:{skill}:{slot}".encode()).digest()[0] % 4
    options = choices[rotation:] + choices[:rotation]
    key = "ABCD"[options.index(choices[answer_index])]
    return {
        "id": f"g_scale_next_systems_{skill}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": key,
        "solution": explanation,
        "reasoning_form": FORMS[slot // 2],
        "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {"kind": "original", "reference": _SOURCES[skill], "quote": False},
        "needs_figure": False,
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return eight distinct, deterministic candidates per prerequisite skill."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return {skill: [_make(seed, skill, slot) for slot in range(8)] for skill in SKILLS}


def generate_by_graph(seed: int = 0) -> dict[str, list[dict]]:
    pools = generate(seed)
    shared = pools.pop("c_free_and_leaks")
    return {"common": shared, "cs": [item for rows in pools.values() for item in rows]}
