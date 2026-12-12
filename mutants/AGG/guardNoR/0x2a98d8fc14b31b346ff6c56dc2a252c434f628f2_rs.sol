pragma solidity ^0.4.23;

contract PoormansHoneyPot {
    bool private _lck_;
    modifier noReentrancy() { require(!_lck_); _lck_ = true; _; _lck_ = false; }

    mapping (address => uint) public balances;

    constructor() public payable {
        store();
    }

    function store() public payable {
        balances[msg.sender] = msg.value;
    }

    function withdraw() public noReentrancy {
        assert (msg.sender.call.value(balances[msg.sender])()) ;
        balances[msg.sender] = 0;
    }


}