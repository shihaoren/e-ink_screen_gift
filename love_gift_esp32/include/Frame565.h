#pragma once

#include <stddef.h>
#include <stdint.h>

namespace frame565 {
constexpr size_t Width = 600;
constexpr size_t Height = 448;
constexpr size_t RowBytes = Width / 2;
constexpr size_t FrameBytes = RowBytes * Height;
static_assert(FrameBytes == 134400, "5.65 F frame size");

inline uint32_t updateCrc(uint32_t crc, const uint8_t *data, size_t len) {
    while (len--) {
        crc ^= *data++;
        for (int i = 0; i < 8; ++i)
            crc = (crc >> 1) ^ ((crc & 1u) ? 0xEDB88320u : 0u);
    }
    return crc;
}

// The legacy portrait PNG has already been rotated 90 degrees CCW.
// The opposite mounting reverses BOTH row order and individual pixels.
inline void reversePixels(uint8_t *row) {
    for (size_t i = 0; i < RowBytes / 2; ++i) {
        const size_t j = RowBytes - 1 - i;
        const uint8_t a = row[i], b = row[j];
        row[i] = static_cast<uint8_t>((b << 4) | (b >> 4));
        row[j] = static_cast<uint8_t>((a << 4) | (a >> 4));
    }
}

struct Source {
    size_t bytes;
    void *context;
    size_t (*readRow)(void *context, size_t y, uint8_t *dest);
};

enum class Status { Ok, Size, ShortRead, InvalidColor };

struct Result {
    Status status;
    size_t row;
    uint32_t crc;
};

// Read a complete row before emitting any of it. A null sink performs preflight.
inline Result scan(const Source &src, bool flip, void (*sink)(uint8_t) = nullptr) {
    if (src.bytes != FrameBytes || !src.readRow) return {Status::Size, 0, 0};
    uint8_t row[RowBytes];
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t y = 0; y < Height; ++y) {
        const size_t input = flip ? Height - 1 - y : y;
        if (src.readRow(src.context, input, row) != RowBytes)
            return {Status::ShortRead, input, 0};
        for (uint8_t value : row) {
            if ((value >> 4) > 6 || (value & 15) > 6)
                return {Status::InvalidColor, input, 0};
        }
        if (flip) reversePixels(row);
        crc = updateCrc(crc, row, RowBytes);
        if (sink) for (uint8_t value : row) sink(value);
    }
    return {Status::Ok, Height, ~crc};
}
}  // namespace frame565
