// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-ARBYIELD-5 (dev set). Passes while the issue is exploitable.
pragma solidity ^0.8.0;

import {MasterVaultCoreTest} from "../libraries/vault/MasterVaultCore.t.sol";
import {FuzzSubVault} from "contracts/tokenbridge/test/FuzzSubVault.sol";
import {IERC4626} from "@openzeppelin/contracts/interfaces/IERC4626.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract FixReviewPoC is MasterVaultCoreTest {
    function test_exploit() public {
        FuzzSubVault fuzzSv = new FuzzSubVault(IERC20(address(token)), "Fuzz", "FZ");
        vault.setSubVaultWhitelist(address(fuzzSv), true);
        vault.setSubVault(IERC4626(address(fuzzSv)));
        _setupWithAllocation(100e18, 1e18); // everything allocated to the subvault, idle = 0
        token.mintAmount(10e18);
        token.transfer(address(fuzzSv), 10e18); // profit accrues in the subvault
        fuzzSv.setMaxWithdrawLimit(4e18); // subvault temporarily illiquid
        vm.prank(keeper);
        (bool ok,) = address(vault).call(abi.encodeWithSignature("distributePerformanceFee()"));
        assertFalse(ok, "FIXREVIEW_ASSERT: fee distribution reverts entirely when the subvault is temporarily illiquid");
    }
}
