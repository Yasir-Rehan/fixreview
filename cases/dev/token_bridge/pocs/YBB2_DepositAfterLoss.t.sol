// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-ARBYIELD-2 (dev set, risk accepted). Passes while the issue is present.
pragma solidity ^0.8.0;

import {MasterVaultScenarioCoreTest} from "../libraries/vault/scenarios/MasterVaultScenarioCore.t.sol";

contract FixReviewPoC is MasterVaultScenarioCoreTest {
    function test_exploit() public {
        _mintTokens(userA, 100);
        _mintTokens(userB, 300);
        _deposit(userA, 100);
        _simulateLoss(50); // vault is now in a loss state
        uint256 sharesB = _deposit(userB, 300); // new depositor enters after the loss
        assertGt(sharesB, 300, "FIXREVIEW_ASSERT: deposit after a loss mints discounted shares (more than 1 per asset)");
    }
}
