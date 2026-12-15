pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) public balances;
    function deposit() public payable { balances[msg.sender] += msg.value; }
    function withdraw() public {
        uint amount = balances[msg.sender];
        uint half = amount / 2;
        balances[msg.sender] = 0;
        require(msg.sender.call.value(half)());
        require(msg.sender.call.value(amount - half)());
    }
}
