pragma solidity ^0.4.24;
contract Guard {
    bool internal locked;
    modifier nonReentrant() { require(!locked); locked = true; _; locked = false; }
}
contract Bank is Guard {
    mapping(address => uint) public balances;
    function deposit() public payable { balances[msg.sender] += msg.value; }
    function withdraw() public nonReentrant {
        uint amount = balances[msg.sender];
        require(msg.sender.call.value(amount)());
        balances[msg.sender] = 0;
    }
}
