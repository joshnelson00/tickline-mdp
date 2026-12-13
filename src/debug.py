# hexdump and other utilities




def hexdump(data: bytes, width: int = 16) -> str:
    rows = []
    for i in range(0, len(data), width):
        chunk = data[i:i + width]
        hex_part = chunk.hex(" ")

        text_chars = []
        for b in chunk:
            if 32 <= b <= 126:
                text_chars.append(chr(b))
            else:
                text_chars.append(".")
        text = "".join(text_chars)

        rows.append(f"{i:04x}  {hex_part:<{width * 3 - 1}}  {text}")
    return "\n".join(rows)
