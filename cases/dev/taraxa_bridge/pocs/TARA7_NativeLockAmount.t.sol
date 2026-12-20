// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-TARA-7 (dev set). Passes while the issue is present.
// Design finding: the fix changes the lock() interface, so this PoC is expected to need an update on the fix commit.
pragma solidity ^0.8.17;

import {Test} from "forge-std/Test.sol";
import {ERC1967Proxy} from "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol";
import {NativeConnector} from "../../src/connectors/NativeConnector.sol";
import {BridgeBase} from "../../src/lib/BridgeBase.sol";
import {Transfer} from "../../src/connectors/TokenState.sol";

contract FixReviewPoC is Test {
    uint256 constant FEE = 1 ether;
    NativeConnector c;

    function settlementFee() external pure returns (uint256) { return FEE; } // this contract plays the bridge

    function setUp() public {
        bytes memory init = abi.encodeCall(NativeConnector.initialize, (BridgeBase(payable(address(this))), address(0xBEEF)));
        c = NativeConnector(payable(address(new ERC1967Proxy(address(new NativeConnector()), init))));
    }

    function test_exploit() public {
        address alice = address(0xA11CE);
        vm.deal(alice, 10 ether);
        vm.prank(alice);
        c.lock{value: 3 ether}(); // Alice intends to bridge 3 ETH; there is no way to state the amount
        Transfer[] memory t = c.state().getTransfers();
        assertEq(t[0].amount, 2 ether, "FIXREVIEW_ASSERT: fee silently deducted from the bridged amount");
    }
}
