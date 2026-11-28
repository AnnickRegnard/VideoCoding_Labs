"""Tests for first_seminar.Node and the Huffman functions that use it
(build_huffman_tree, generate_huffman_codes)."""
import pytest

from first_seminar import Node, build_huffman_tree, generate_huffman_codes

# Classic textbook example (Cormen et al., "Introduction to Algorithms",
# section 16.3): an optimal code has total cost sum(freq * len) = 224.
CLRS_SYMBOLS = ["a", "b", "c", "d", "e", "f"]
CLRS_FREQ = [45, 13, 12, 16, 9, 5]
CLRS_OPTIMAL_COST = 224


def decode(bits, codes):
    """Greedy prefix-code decoder written for the tests."""
    inverse = {c: s for s, c in codes.items()}
    out, cur = [], ""
    for bit in bits:
        cur += bit
        if cur in inverse:
            out.append(inverse[cur])
            cur = ""
    assert cur == "", "bitstream ended in the middle of a code word"
    return out


# --------------------------------------------------------------------------
# Node
# --------------------------------------------------------------------------

def test_node_stores_fields_and_starts_without_children():
    n = Node("x", 3)
    assert (n.symbol, n.frequency, n.left, n.right) == ("x", 3, None, None)


def test_node_orders_by_frequency():
    assert Node("a", 1) < Node("b", 2)
    assert not Node("a", 2) < Node("b", 1)
    assert not Node("a", 2) < Node("b", 2)


# --------------------------------------------------------------------------
# build_huffman_tree
# --------------------------------------------------------------------------

def test_tree_root_frequency_is_total_and_leaves_are_the_symbols():
    root = build_huffman_tree(CLRS_SYMBOLS, CLRS_FREQ)
    assert root.frequency == sum(CLRS_FREQ)

    leaves = []

    def walk(n):
        if n.left is None and n.right is None:
            leaves.append((n.symbol, n.frequency))
        else:
            # Huffman trees are full binary trees: internal nodes have 2 children.
            assert n.left is not None and n.right is not None
            assert n.frequency == n.left.frequency + n.right.frequency
            walk(n.left)
            walk(n.right)
    walk(root)
    assert sorted(leaves) == sorted(zip(CLRS_SYMBOLS, CLRS_FREQ))


# --------------------------------------------------------------------------
# generate_huffman_codes
# --------------------------------------------------------------------------

def test_codes_are_prefix_free_and_cover_every_symbol():
    codes = generate_huffman_codes(build_huffman_tree(CLRS_SYMBOLS, CLRS_FREQ))
    assert set(codes) == set(CLRS_SYMBOLS)
    words = list(codes.values())
    for a in words:
        assert set(a) <= {"0", "1"} and a
        for b in words:
            if a is not b:
                assert not b.startswith(a)


def test_codes_have_optimal_total_length():
    codes = generate_huffman_codes(build_huffman_tree(CLRS_SYMBOLS, CLRS_FREQ))
    cost = sum(f * len(codes[s]) for s, f in zip(CLRS_SYMBOLS, CLRS_FREQ))
    assert cost == CLRS_OPTIMAL_COST


def test_more_frequent_symbols_never_get_longer_codes():
    codes = generate_huffman_codes(build_huffman_tree(CLRS_SYMBOLS, CLRS_FREQ))
    pairs = sorted(zip(CLRS_FREQ, CLRS_SYMBOLS), reverse=True)
    lengths = [len(codes[s]) for _, s in pairs]
    assert lengths == sorted(lengths)


def test_encode_then_decode_returns_the_sequence():
    seq = [1, 1, 1, 6, 6, 4, 7, 7, 7, 7, 8, 8, 5, 3, 3, 3, 3, 3, 3]
    symbols = sorted(set(seq))
    codes = generate_huffman_codes(
        build_huffman_tree(symbols, [seq.count(s) for s in symbols]))
    bits = "".join(codes[s] for s in seq)
    assert decode(bits, codes) == seq


def test_calls_without_dict_do_not_share_state():
    a = generate_huffman_codes(build_huffman_tree(["x", "y"], [1, 2]))
    b = generate_huffman_codes(build_huffman_tree(["p", "q"], [1, 2]))
    assert set(a) == {"x", "y"} and set(b) == {"p", "q"}


def test_single_symbol_gets_a_non_empty_code():
    # A uniform block has one symbol; its bitstream must not be empty,
    # otherwise the number of symbols cannot be recovered.
    codes = generate_huffman_codes(build_huffman_tree([0], [64]))
    assert len(codes[0]) >= 1
