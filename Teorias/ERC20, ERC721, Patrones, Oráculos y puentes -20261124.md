# Desarrollo de software para blockchain 2026

# Clase - ERC20, ERC721, patrones, oráculos y puentes

## Conceptos

- Estándares más utilizados
- ERC-4337 (Account Abstraction / Smart Accounts)
- Patrones
- Oráculos y puentes

## Ethereum Request for Comment

Los estándares ERC (Ethereum Request for Comment) definen reglas y convenciones que permiten la interoperabilidad entre contratos y aplicaciones en la red Ethereum. Estos estándares garantizan compatibilidad entre proyectos, evitan duplicación de esfuerzos y aumentan la seguridad del ecosistema.

https://eips.ethereum.org/

Cada número de estándar ERC, como ERC-20, ERC-721, etc., identifica un estándar específico con reglas y características particulares para un tipo de token o funcionalidad en Ethereum. Los desarrolladores pueden seguir estos estándares para asegurarse de que sus tokens y contratos inteligentes funcionan de manera coherente con otros en la red, lo que facilita la integración y la interacción entre diferentes aplicaciones y servicios basados en Ethereum.

### Fungible y no fungible

El término "fungible" se refiere a la propiedad de un activo o un bien que es intercambiable por otro de la misma clase o tipo de manera equivalente y sin pérdida de valor. En otras palabras, si algo es fungible, significa que una unidad de ese activo o bien es igual en valor y características a cualquier otra unidad de la misma clase.

Por otro lado, los activos no fungibles (NFT) son aquellos que no son intercambiables uno por uno de manera equivalente, ya que cada unidad es única e indivisible.

## OpenZeppelin

Es una de las principales bibliotecas de contratos inteligentes para Ethereum y EVM. Proporciona implementaciones seguras y auditadas de los estándares más utilizados (como ERC‑20, ERC‑721, ERC‑1155) y patrones de seguridad, lo que permite a los desarrolladores crear contratos confiables sin reinventar la rueda. También ofrece herramientas para gestionar permisos, actualizaciones y pruebas de seguridad.

- https://docs.openzeppelin.com/
- https://docs.openzeppelin.com/contracts

## ERC20

Los tokens fungibles representan activos intercambiables (como monedas o puntos). En Ethereum, el estándar ERC‑20 define la interfaz mínima para crear tokens fungibles.

La especificación original para ERC-20 se encuentra en el Ethereum Improvement Proposal (EIP) número 20. Se puede consultar en el repositorio de GitHub de Ethereum o en el sitio web oficial de Ethereum EIP.

- EIP: https://eips.ethereum.org/EIPS/eip-20
- Documentación en OpenZeppelin: https://docs.openzeppelin.com/contracts/5.x/erc20
- Código del contrato: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/token/ERC20/ERC20.sol

### Métodos

En un contrato ERC-20 (Ethereum Request for Comment 20), existen varios métodos/eventos estándar que son considerados importantes y se utilizan comúnmente para interactuar con los tokens ERC-20.

- `balanceOf(address _owner) returns (uint256)`: este método permite consultar el saldo de tokens de una dirección específica. Proporciona información sobre cuántos tokens ERC-20 posee una dirección determinada.
- `transfer(address _to, uint256 _value) returns (bool)`: este método se utiliza para transferir tokens ERC-20 a otra dirección. Es fundamental para realizar transacciones de tokens entre usuarios.
- `transferFrom(address _from, address _to, uint256 _value) returns (bool)`: este método se utiliza para permitir que una dirección autorizada (generalmente a través del método `approve`) transfiera tokens desde una dirección a otra. Es esencial para implementar casos de uso como intercambios y contratos de tokens.
- `approve(address _spender, uint256 _value) returns (bool)`: este método se utiliza para autorizar a una dirección específica a gastar una cantidad específica de tokens en nombre del titular. Se utiliza en combinación con `transferFrom` para permitir transacciones seguras y controladas.
- `allowance(address _owner, address _spender) returns (uint256)`: este método permite consultar la cantidad de tokens que una dirección autorizada (el "gastador") puede gastar en nombre del titular de los tokens.

### Eventos

- `Transfer(address indexed _from, address indexed _to, uint256 _value)`: este evento se emite cuando se realiza una transferencia de tokens desde una dirección (`_from`) a otra dirección (`_to`). El índice `indexed` se utiliza para facilitar la búsqueda de eventos específicos en registros de eventos.
- `Approval(address indexed _owner, address indexed _spender, uint256 _value)`: este evento se emite cuando se aprueba a una dirección (`_spender`) para gastar una cantidad específica de tokens en nombre del titular (`_owner`).

### Extensiones modernas

- **ERC20Permit (EIP‑2612):** firmas off‑chain para autorizar transferencias sin enviar transacción (mejor UX/costos). https://docs.openzeppelin.com/contracts/5.x/api/token/erc20#ERC20Permit
- **ERC20Votes:** agrega snapshots/ponderación para gobernanza. https://docs.openzeppelin.com/contracts/5.x/api/token/erc20#ERC20Votes

## ERC‑4626: Tokenized Vaults

Bóvedas estandarizadas que tokenizan depósitos (DeFi).

- https://eips.ethereum.org/EIPS/eip-4626
- https://docs.openzeppelin.com/contracts/5.x/erc4626

## ERC721 (NFT)

La especificación original para ERC-721 se encuentra en el Ethereum Improvement Proposal (EIP) número 721. Se puede consultar en el repositorio de GitHub de Ethereum o en el sitio web oficial de Ethereum EIP.

- EIP: https://eips.ethereum.org/EIPS/eip-721
- Doc OpenZeppelin: https://docs.openzeppelin.com/contracts/5.x/erc721
- Implementación: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/token/ERC721/ERC721.sol

En un contrato ERC-721 (Ethereum Request for Comment 721), los métodos y eventos más importantes son aquellos que permiten la creación y transferencia de tokens no fungibles (NFT), así como el seguimiento de estas acciones.

### Métodos principales

- `balanceOf(address _owner) returns (uint256)`: permite consultar el saldo de tokens ERC-721 de una dirección específica. Proporciona información sobre cuántos NFT posee una dirección determinada.
- `ownerOf(uint256 _tokenId) returns (address)`: este método permite determinar el propietario de un NFT específico identificado por su ID de token (`_tokenId`).
- `transferFrom(address _from, address _to, uint256 _tokenId)`: se utiliza para transferir la propiedad de un NFT de una dirección (`_from`) a otra dirección (`_to`). Requiere que el remitente tenga permiso del propietario actual del NFT o que sea el propietario actual.
- `approve(address _approved, uint256 _tokenId)`: permite a un propietario de NFT otorgar permiso a otra dirección (`_approved`) para transferir un NFT específico (`_tokenId`) en su nombre.
- `setApprovalForAll(address _operator, bool _approved)`: este método permite a un propietario de NFT otorgar permiso a una dirección (`_operator`) para transferir todos sus NFT en su nombre (o revocar ese permiso).

### Eventos principales

- `Transfer(address indexed _from, address indexed _to, uint256 indexed _tokenId)`: este evento se emite cuando se realiza una transferencia exitosa de un NFT desde una dirección (`_from`) a otra dirección (`_to`). Los índices `indexed` se utilizan para facilitar la búsqueda de eventos específicos.
- `Approval(address indexed _owner, address indexed _approved, uint256 indexed _tokenId)`: se emite cuando un propietario de NFT otorga permiso a una dirección (`_approved`) para transferir un NFT específico (`_tokenId`) en su nombre.
- `ApprovalForAll(address indexed _owner, address indexed _operator, bool _approved)`: se emite cuando un propietario de NFT otorga o revoca permiso a una dirección (`_operator`) para transferir todos sus NFT en su nombre.

## ERC‑1155

Múltiples tipos (fungibles y no fungibles) en un mismo contrato. Optimiza gas y facilita operaciones masivas (p. ej., mintear/enviar muchos IDs en una sola transacción).

https://docs.openzeppelin.com/contracts/5.x/erc1155

## Account Abstraction y Smart Accounts

El estándar ERC‑4337 introduce Account Abstraction (AA): cuentas de usuario que se comportan como contratos inteligentes con lógica de validación propia (recuperación social, límites de gasto, multifirma, pagos de gas con tokens, etc.).

https://docs.openzeppelin.com/contracts/5.x/account-abstraction

**Componentes clave:**

- **EntryPoint:** coordina operaciones.
- **Bundlers:** agregan UserOps.
- **Paymasters:** pagan gas.
- **Smart Account:** reglas del usuario.

### Flujo

```
Usuario → Smart Account → Bundler → EntryPoint → Paymaster (opcional) → Smart Account → Contrato destino
```

#### 1. El usuario prepara una UserOperation

En lugar de firmar una transacción, el usuario (o su app) crea una estructura `UserOperation`. Esta estructura se manda fuera de la blockchain a un Bundler (similar a un "miner" de UserOps).

#### 2. El Bundler recoge varias UserOps

El Bundler junta muchas `UserOperation` y las mete en una sola transacción que llama a:

```solidity
EntryPoint.handleOps(userOps[], beneficiary);
```

Esa transacción sí se envía on-chain a través del EntryPoint (el contrato central del sistema).

#### 3. El EntryPoint valida

El EntryPoint hace varias cosas importantes:

- Llama al método `validateUserOp` de cada Smart Account.
- Verifica la firma, el nonce, los límites, etc.
- Si hay un Paymaster, también llama a su `validatePaymasterUserOp`.
- Ejecuta las operaciones (`execute` o `call`) del Smart Account.

Al final, cobra las tasas de gas (al usuario o al Paymaster) y envía los fondos al `beneficiary` (el Bundler).

#### 4. La Smart Account ejecuta

En ese momento se realiza la acción real, igual que una transacción normal, pero iniciada por lógica de contrato.

#### 5. El Paymaster (opcional) paga el gas

Si el usuario usa un Paymaster, éste valida que cubre los costos de gas. Puede aplicar reglas: lista blanca, límites, staking, etc. Luego, el EntryPoint le cobra el gas al Paymaster, no al usuario.

→ Esto permite "gasless transactions".

## Patrones de diseño

Los patrones de diseño de smart contracts son análogos a los patrones de diseño de software en la programación tradicional, pero están adaptados a las particularidades y desafíos de la blockchain. Algunos de estos desafíos incluyen la inmutabilidad de los contratos, las limitaciones en el uso de gas, la seguridad y la prevención de ataques comunes como reentrancy attack.

### Checks-Effects-Interactions

Este patrón previene ataques de reentrancia asegurando que todas las interacciones externas se realicen después de actualizar el estado del contrato.

- Más detalles y ejemplos en Solidity Patterns: https://fravoll.github.io/solidity-patterns/checks_effects_interactions.html
- Discusión general sobre su importancia en la seguridad de Solidity en DEV Community: https://dev.to/zaryab2000/the-significance-of-check-effects-interaction-pattern-5hn6

### Circuit Breaker (Emergency Stop)

Este patrón generalmente implica una funcionalidad que permite pausar o detener la interacción con el contrato en situaciones de emergencia o anomalías.

### Proxy o Upgrade

Permite actualizar contratos inteligentes a pesar de su naturaleza inmutable.

El flujo general sería así:

1. **Despliegue del contrato de implementación:** primero, se despliega el contrato, por ejemplo `SafeBank` (o cualquier contrato que contenga tu lógica de negocio), en la blockchain. Este contrato contiene las funciones/métodos que deseas que maneje la aplicación.
2. **Despliegue del contrato Proxy:** luego, se despliega el contrato Proxy, pasando la dirección del contrato `SafeBank` como parámetro al constructor del Proxy. Esto establece el contrato de implementación inicial al que el Proxy delegará las llamadas.
3. **Interacción a través del Proxy:** los usuarios interactúan con el contrato Proxy, no directamente con `SafeBank`. Cuando un usuario llama a una función en el Proxy, este contrato delega la llamada a `SafeBank` (o a la implementación actual).
4. **Actualización:** si en el futuro se desea cambiar la lógica del contrato, se puede desplegar un nuevo contrato de implementación y luego llamar a la función `upgrade` en el contrato Proxy para cambiar la dirección de la implementación al nuevo contrato. Esto permite actualizar la lógica del contrato sin cambiar la dirección del contrato con el que los usuarios interactúan.

Es importante entender que el storage del estado de las estructuras queda en el contrato proxy, y en caso de una actualización de la implementación se deberán respetar las estructuras que fueron definidas, sobre todo en el orden en que lo fueron, para no romper accesos a la memoria.

#### El bloque assembly del Proxy

- `assembly { ... }`: indica el comienzo de un bloque de código de ensamblador en línea. Solidity permite el uso de ensamblador para operaciones de bajo nivel.
- `let ptr := mload(0x40)`: esta línea asigna a `ptr` la dirección del espacio libre de memoria. `mload(0x40)` carga el contenido de la memoria en la dirección `0x40`, que por convención contiene el puntero al espacio libre de memoria.
- `calldatacopy(ptr, 0, calldatasize())`: copia los datos de la llamada entrante (calldata) al espacio de memoria libre. `calldatacopy` es una función de bajo nivel que copia los datos de la llamada a una ubicación de memoria. `ptr` es el destino, `0` es el índice inicial de los datos de la llamada, y `calldatasize()` es el tamaño de los datos de la llamada.
- `let result := delegatecall(gas(), _impl, ptr, calldatasize(), 0, 0)`: realiza una llamada de delegación (`delegatecall`) al contrato en la dirección `_impl` (el contrato de implementación). Esta llamada utiliza todo el gas disponible, la dirección del contrato de implementación y los datos de la llamada copiados en memoria. `delegatecall` es similar a una llamada normal, pero mantiene el contexto del contrato que lo llama (en este caso, el contrato Proxy), incluyendo el almacenamiento y el balance de ETH.
- `let size := returndatasize()`: después de que se ejecuta `delegatecall`, esta línea asigna a `size` el tamaño de los datos devueltos por la llamada.
- `returndatacopy(ptr, 0, size)`: copia los datos devueltos por la llamada de delegación de vuelta a la memoria, empezando en la posición `ptr`.
- `switch result`: evalúa el resultado de la llamada de delegación.
  - `case 0 { revert(ptr, size) }`: si `result` es 0, significa que la llamada de delegación falló. En este caso, se revierte toda la transacción y se devuelven los datos de error.
  - `default { return(ptr, size) }`: si `result` no es 0, significa que la llamada fue exitosa. Los datos de retorno se envían de vuelta al llamador original.

### Restricted Access

Se refiere a restringir el acceso a ciertas funciones del contrato solo a usuarios autorizados.

### Pull Over Push for Payments

También conocido como "Secure Withdrawal Pattern", este patrón sugiere que los contratos deben permitir que los usuarios retiren fondos en lugar de enviarlos directamente, para mitigar riesgos.

### Factory Contract

Involucra el uso de un contrato para crear otros contratos.

### Oracle

Los contratos inteligentes no pueden acceder directamente a datos del mundo real. Los oráculos son servicios externos que proveen estos datos. Este patrón gestiona cómo los contratos interactúan con oráculos de manera segura y confiable.

## Oráculos

### Conceptos

- **On-chain:** hace referencia a todas las acciones, transacciones o datos que están almacenados y verificados en la blockchain. Todo lo que es on-chain es inmutable y transparente, formando parte del registro público de la blockchain. Las transacciones on-chain requieren la verificación por parte de la red y consumen gas en Ethereum.
- **Off-chain:** se refiere a las actividades o datos que no se registran en la blockchain. Estos pueden incluir cálculos, procesamiento de datos o almacenamiento que se realiza fuera de la cadena por razones de eficiencia, privacidad o costos. Las acciones off-chain pueden ser más rápidas y menos costosas, pero no ofrecen la misma seguridad y transparencia que las on-chain.

### ¿Qué es un oráculo?

Un oráculo es un sistema que proporciona datos del mundo real a la cadena de bloques. Actúa como puente entre la blockchain (que es un sistema cerrado y determinista) y fuentes de datos externas. Los oráculos permiten a los contratos inteligentes reaccionar a eventos y acceder a información fuera de la blockchain, que de otra manera serían inaccesibles, como precios del mercado, resultados de eventos, condiciones climáticas, etc. Son cruciales para muchas aplicaciones descentralizadas que requieren datos externos para operar eficazmente.

Algunas características:

- **Intermediarios de datos:** facilitan la transferencia de datos del mundo real a la blockchain.
- **Fuente de información externa:** proveen información que no está inherentemente disponible en la blockchain, como precios del mercado, resultados deportivos o datos climáticos.
- **Variedad de fuentes:** pueden obtener datos de diversas fuentes, incluidas bases de datos, sitios web o dispositivos físicos (IoT).
- **Confianza y seguridad:** la confiabilidad de un oráculo es crítica, ya que los contratos inteligentes dependen de la exactitud de los datos proporcionados.
- **Descentralización:** idealmente, los oráculos deben ser descentralizados para evitar puntos únicos de fallo y manipulación.
- **Integración con contratos inteligentes:** interactúan con contratos inteligentes para ejecutar acciones basadas en los datos recibidos.

### Chainlink

Chainlink es una red de oráculos descentralizada que permite que los contratos inteligentes en plataformas de blockchain interactúen de manera segura con fuentes de datos externas, APIs y eventos del mundo real. Está compuesta por una red de nodos llamados "nodos Chainlink" que recuperan y verifican datos fuera de la cadena y luego los entregan a los contratos inteligentes. La naturaleza descentralizada y resistente a la manipulación de Chainlink garantiza la confiabilidad y precisión de los datos, lo que lo convierte en un componente crítico para habilitar aplicaciones de contratos inteligentes sin necesidad de confianza y ricas en datos en diversas industrias, incluyendo DeFi, seguros, cadena de suministro y más. Utiliza su criptomoneda nativa, LINK, para varias funciones dentro de la red, incluyendo incentivos para nodos y pagos por solicitudes de datos.

Más info: https://research.chain.link/whitepaper-v2.pdf

#### Links de Chainlink

- https://docs.chain.link/ccip/tutorials/cross-chain-tokens
- https://docs.chain.link/ccip/tutorials/programmable-token-transfers
- https://docs.chain.link/ccip/tutorials/send-arbitrary-data
- https://docs.chain.link/chainlink-automation/guides/compatible-contracts
- https://dev.chain.link/products/data

## Puentes e interoperabilidad cross‑chain

Las blockchains son como islas: necesitamos puentes para mover activos y mensajes entre cadenas. Riesgos históricos: verificación defectuosa, validadores comprometidos, wrapping con bugs.

### Chainlink CCIP

Protocolo moderno para mensajería + tokens entre redes con seguridad multicapa.

https://docs.chain.link/ccip/tutorials/cross-chain-tokens

```
Usuario
  ↓
CrossChainSender (en red origen)
  ↓ → crea mensaje (receiver, data)
  ↓ → llama a ccipSend()
  ↓
Chainlink Router (on-chain)
  ↓ → red de nodos Chainlink
  ↓
Chainlink Router (en red destino)
  ↓
CrossChainReceiver (en red destino)
  ↓
Ejecución del mensaje o acción final
```

## Seguridad y auditoría

La seguridad es esencial por la inmutabilidad. A continuación, más vulnerabilidades clave con ejemplos y mitigaciones.

- **Front‑running (Sandwich Attacks):** riesgo por MEV/mempool. Mitigar con commit‑reveal, precios fijos por bloque o canales privados.
  - MEV: https://ethereum.org/en/developers/docs/mev/
- **Integer overflow/underflow:** usar Solidity 0.8+ (revierten por defecto) o `SafeMath` en versiones antiguas.
  - Notas 0.8.0: https://docs.soliditylang.org/en/v0.8.0/080-breaking-changes.html
- **Uso incorrecto de delegatecall:** usar proxies auditados (Transparent/UUPS), `onlyAdmin` y validar implementaciones.
  - EIP‑1967: https://eips.ethereum.org/EIPS/eip-1967

### OWASP Smart Contract Top 10

Es un documento de concientización estándar que tiene como objetivo brindar a los desarrolladores y equipos de seguridad de Web3 información sobre las 10 principales vulnerabilidades encontradas en los contratos inteligentes.

https://owasp.org/www-project-smart-contract-top-10/
