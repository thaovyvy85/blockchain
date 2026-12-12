pragma solidity 0.4.26;

contract C {
    function f(address a) public {
        (bool ok, ) = a.call.value(1)("");
        require(ok);
    }
}
