"""
Test for Exercise 7: 
a sample sequence is encoded with RLE and decoded back to check we recover 
the original. Then the (value, count) pairs of the RLE output are used as the
symbols of a Huffman tree, and the resulting codes are used to encode the RLE
output into a bitstream.

RLE logic taken from:
https://www.geeksforgeeks.org/python/run-length-encoding-python/
"""

from first_seminar import ColorTranslator, build_huffman_tree, generate_huffman_codes


if __name__ == "__main__":
    zigzagged = [1, 1, 1, 6, 6, 4, 7, 7, 7, 7, 8, 8, 5, 3, 3, 3, 3, 3, 3]

    rle_encoder = ColorTranslator()
    rle = rle_encoder.rle_encode(zigzagged)

    print("RLE output: ", rle)

    rle_decoder = ColorTranslator()
    zigzagged_recovered = rle_encoder.rle_decode(rle)

    print("RLE decoder output: ", zigzagged_recovered)

    # 2. Symbols of the RLE output: each (value, count) pair, and how often
    #    each pair appears
    pairs = list(zip(rle[0::2], rle[1::2]))
    symbols = list(dict.fromkeys(pairs))
    freq = [pairs.count(s) for s in symbols]
    print("\nRLE symbols (value, count):", symbols)
    print("Frequencies:", freq)

    # 3. Build Huffman tree and codes
    root = build_huffman_tree(symbols, freq)
    huffman_codes = generate_huffman_codes(root)

    print("\nGenerated Huffman codes:")
    for sym, code in huffman_codes.items():
        print(f"  Symbol {sym} -> {code}")

    # 4. Encode the RLE output using Huffman codes
    encoded_bitstream = "".join(huffman_codes[sym] for sym in pairs)
    print("\nEncoded bitstream:", encoded_bitstream)
