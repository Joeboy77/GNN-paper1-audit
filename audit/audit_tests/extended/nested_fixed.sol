pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) public balances;
    function deposit() public payable { balances[msg.sender] += msg.value; }
    function withdraw(uint amount) public {
        if (amount > 0) {
            if (balances[msg.sender] >= amount) {
                balances[msg.sender] -= amount;
                require(msg.sender.call.value(amount)());
            }
        }
    }
}
