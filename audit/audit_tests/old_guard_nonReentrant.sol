pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) balances;
    bool locked;
    modifier nonReentrant() { require(!locked); locked = true; _; locked = false; }
    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }
    function withdraw(uint amount) public nonReentrant {
        require(balances[msg.sender] >= amount);
        require(msg.sender.call.value(amount)());
        balances[msg.sender] -= amount;
    }
}
