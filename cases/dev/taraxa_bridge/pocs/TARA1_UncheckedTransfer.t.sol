// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-TARA-1 (dev set). Passes while the issue is exploitable.
pragma solidity ^0.8.17;

import {Test} from "forge-std/Test.sol";
import {ERC1967Proxy} from "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {ERC20LockingConnector} from "../../src/connectors/ERC20LockingConnector.sol";
import {BridgeBase} from "../../src/lib/BridgeBase.sol";
import {Transfer} from "../../src/connectors/TokenState.sol";

/// Non-conforming ERC-20: transfer() returns false instead of reverting and moves nothing.
contract FalseReturningToken {
    mapping(address => uint256) public balanceOf;
    function mint(address to, uint256 v) external { balanceOf[to] += v; }
    function transfer(address, uint256) external pure returns (bool) { return false; }
    function transferFrom(address, address, uint256) external pure returns (bool) { return false; }
    function approve(address, uint256) external pure returns (bool) { return true; }
    function allowance(address, address) external pure returns (uint256) { return 0; }
    function totalSupply() external pure returns (uint256) { return 0; }
}

contract FixReviewPoC is Test {
    FalseReturningToken token;
    ERC20LockingConnector connector;
    address alice = address(0xA11CE);

    function setUp() public {
        token = new FalseReturningToken();
        // this test contract plays the bridge (onlyBridge caller)
        bytes memory init = abi.encodeCall(
            ERC20LockingConnector.initialize, (BridgeBase(payable(address(this))), IERC20(address(token)), address(0xBEEF))
        );
        connector = ERC20LockingConnector(payable(address(new ERC1967Proxy(address(new ERC20LockingConnector()), init))));
        token.mint(address(connector), 100);
    }

    function test_exploit() public {
        Transfer[] memory t = new Transfer[](1);
        t[0] = Transfer(alice, 100);
        connector.applyState(abi.encode(t)); // bridge delivers Alice's 100 tokens
        // Vulnerable: the call succeeded, but Alice received nothing and the connector still holds the tokens.
        assertEq(token.balanceOf(alice), 0, "FIXREVIEW_ASSERT: applyState succeeded without delivering tokens");
    }
}
