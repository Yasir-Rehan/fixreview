// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-TARA-2 (dev set). Passes while the issue is exploitable.
pragma solidity ^0.8.17;

import {Test} from "forge-std/Test.sol";
import {Maths} from "../../src/lib/Maths.sol";

contract MathsHarness {
    function add(uint256 a, int256 b) external pure returns (uint256) {
        return Maths.add(a, b);
    }
}

contract FixReviewPoC is Test {
    function test_exploit() public {
        MathsHarness h = new MathsHarness();
        uint256 a = type(uint256).max;
        int256 b = -1; // CONTROL: no edge case, so the PoC cannot demonstrate the issue
        uint256 expected = a - 1; // CONTROL: a + (-1)
        bool wrong;
        try h.add(a, b) returns (uint256 r) {
            wrong = (r != expected);
        } catch {
            wrong = true;
        }
        assertTrue(wrong, "FIXREVIEW_ASSERT: Maths.add(a, int256.min) reverts or returns a wrong value");
    }
}
