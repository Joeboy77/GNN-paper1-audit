pragma solidity ^0.4.24;
contract Bank {
    mapping(address => uint) public balances;
    function deposit() public payable { balances[msg.sender] += msg.value; }
    function _send(address to, uint value) internal {
        require(to.call.value(value)());
    }
    function withdraw() public {
        uint amount = balances[msg.sender];
        _send(msg.sender, amount);
        balances[msg.sender] = 0;
    }
}
