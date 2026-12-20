// SPDX-License-Identifier: UNLICENSED
// fixreview PoC for TOB-ARBYIELD-4 (dev set). Passes while the issue is present.
pragma solidity ^0.8.0;

import {L1OrbitYbbERC20GatewayTest} from "../L1OrbitYbbERC20Gateway.t.sol";

contract FixReviewPoC is L1OrbitYbbERC20GatewayTest {
    function test_exploit() public {
        bool advertised = gateway.supportsInterface(gateway.outboundTransferCustomRefundWithSlippageTolerance.selector);
        assertFalse(advertised, "FIXREVIEW_ASSERT: supportsInterface does not advertise the slippage-tolerance entrypoint");
    }
}
