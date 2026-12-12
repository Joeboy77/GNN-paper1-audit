pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) balances;
    bool locked;
    modifier noReentrancy() { require(!locked); locked = true; _; locked = false; }
    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }
    function withdraw(uint amount) public noReentrancy {
        require(balances[msg.sender] >= amount);
        require(msg.sender.call.value(amount)());
        balances[msg.sender] -= amount;
    }
}
