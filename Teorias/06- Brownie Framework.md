# Desarrollo de software para blockchain 2023

# Clase 04 - Brownie

## Brownie

Es un framework de desarrollo, testing y despliegue para smart contracts de la EVM.

- Permite escribir scripts de prueba y de despliegue utilizando Python.
- Puede interactuar con Ganache, que es una cadena de bloques Ethereum local para pruebas.
- Mantiene un historial detallado de todas las transacciones y eventos relacionados con los contratos, lo que facilita la revisión y el análisis.
- Tiene soporte para múltiples cuentas, lo que facilita la simulación de diferentes escenarios y actores en el proceso de prueba.

## Uso

Doc: https://eth-brownie.readthedocs.io/en/stable/

Comandos:

```bash
brownie init
brownie compile
brownie console
brownie run <script name>
brownie test
```

Config: `brownie-config.yaml`
