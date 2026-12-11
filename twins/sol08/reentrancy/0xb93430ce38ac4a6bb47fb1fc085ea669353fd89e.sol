/*
 * @source: etherscan.io 
 * @author: -
 * @vulnerable_at_lines: 38
 */

pragma solidity 0.8.19; // twin of reentrancy/0xb93430ce38ac4a6bb47fb1fc085ea669353fd89e.sol, twin_rules v1

contract PrivateBank
{
    mapping (address => uint) public balances;
        
    uint public MinDeposit = 1 ether;
    
    Log TransferLog;
    
    constructor(address _lib)
    {
        TransferLog = Log(_lib);
    }
    
    function Deposit()
    public
    payable
    {
        if(msg.value >= MinDeposit)
        {
            balances[msg.sender]+=msg.value;
            TransferLog.AddMessage(msg.sender,msg.value,"Deposit");
        }
    }
    
    function CashOut(uint _am) public
    {
        if(_am<=balances[msg.sender])
        {            
            // <yes> <report> REENTRANCY
            (bool success, ) = msg.sender.call{value: _am}(""); if(success)
            {
                unchecked { balances[msg.sender]-=_am; }
                TransferLog.AddMessage(msg.sender,_am,"CashOut");
            }
        }
    }
    
    fallback() external payable{}    
    
}

contract Log 
{
   
    struct Message
    {
        address Sender;
        string  Data;
        uint Val;
        uint  Time;
    }
    
    Message[] public History;
    
    Message LastMsg;
    
    function AddMessage(address _adr,uint _val,string memory _data)
    public
    {
        LastMsg.Sender = _adr;
        LastMsg.Time = block.timestamp;
        LastMsg.Val = _val;
        LastMsg.Data = _data;
        History.push(LastMsg);
    }
}