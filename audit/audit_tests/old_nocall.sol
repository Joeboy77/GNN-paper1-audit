pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) balances;
    mapping(address => uint) pending;
    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }
    function withdraw(uint amount) public {
        require(balances[msg.sender] >= amount);
        pending[msg.sender] += amount;
        balances[msg.sender] -= amount;
    }
}
