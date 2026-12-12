pragma solidity ^0.6.0;
contract Bank {
    mapping(address => uint) public balances;
    fallback() external payable {
        uint amount = balances[msg.sender];
        (bool ok, ) = msg.sender.call.value(amount)("");
        require(ok);
        balances[msg.sender] = 0;
    }
}
