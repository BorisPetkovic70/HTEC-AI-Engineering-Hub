# C++ code review

Reviews C++ changes against the embedded coding guidelines.

## What it checks

- Memory: leaks, dangling pointers, buffer sizes
- Concurrency: data shared with interrupts
- Style: the rules in the coding guidelines

## Example

Ask your AI tool to review a change like this one:

```cpp
void read_sensor(std::uint8_t* buffer) {
    std::memcpy(buffer, sensor_data, 64);  // how large is buffer?
}
```
