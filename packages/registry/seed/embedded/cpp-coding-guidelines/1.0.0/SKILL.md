---
name: cpp-coding-guidelines
description: C++ coding guidelines for embedded projects. Use when writing or changing C++ code.
---

# C++ coding guidelines

1. Use `std::unique_ptr` for ownership; a raw pointer never owns anything.
2. Use fixed-width types such as `std::uint32_t` for registers and protocols.
3. Allocate memory only during startup.
4. Mark functions that can't fail as `noexcept`.
