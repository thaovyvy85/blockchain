/*
 * @source: http://blockchain.unica.it/projects/ethereum-survey/attacks.html#simpledao
 * @author: -
 * @vulnerable_at_lines: 19
 */

pragma solidity 0.8.19; // twin of reentrancy/simple_dao.sol, twin_rules v1

contract SimpleDAO {
  mapping (address => uint) public credit;

  function donate(address to) public payable {
    credit[to] += msg.value;
  }

  function withdraw(uint amount) public {
    if (credit[msg.sender]>= amount) {
      // <yes> <report> REENTRANCY
      (bool res, ) = msg.sender.call{value: amount}("");
      unchecked { credit[msg.sender]-=amount; }
    }
  }

  function queryCredit(address to) public returns (uint){
    return credit[to];
  }
}
