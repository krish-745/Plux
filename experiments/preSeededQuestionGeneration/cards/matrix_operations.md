# Skill Card: Matrix Multiplication (`matrix_operations`)

Status: approved (human-verified on 2026-11-29; added matrix powers, rank-1 outer product shortcut, and symmetric product conditions)

## [c1] Definition and Scope Boundary
Matrix multiplication combines an `m x p` matrix `A` and a `p x n` matrix `B` into an `m x n` matrix `C = AB`.
- **In scope** (multiplication focus per plan): dimension compatibility, entry-wise dot-product formula, row/column linear-combination views, algebraic laws (associativity, distributivity, non-commutativity, zero divisors), transpose of a product `(AB)^T = B^T A^T`, trace of a product `tr(AB) = tr(BA)`, scalar multiplication count, powers of square matrices, and block (partitioned) matrix multiplication.
- **Out of scope**: determinants (`determinants`), Gaussian elimination (`elementary_row_operations`), matrix inverses (`matrix_inverse`), and eigenvalues (`eigenvalues_eigenvectors`).

## [c2] Formal Definition and Dimension Rules
- **Compatibility**: `AB` is defined if and only if the number of **columns of `A`** equals the number of **rows of `B`**. If `A` is `m x p` and `B` is `p x n`, then `AB` has size `m x n`.
- **Entry formula**: for `1 <= i <= m` and `1 <= j <= n`,
  `(AB)_{ij} = sum_{k=1}^{p} A_{ik} B_{kj}`
  (the dot product of row `i` of `A` with column `j` of `B`).
- **Linear-combination views**:
  - Column `j` of `AB` is a linear combination of the **columns of `A`** weighted by the entries of column `j` of `B`: `(AB)_{:,j} = A * B_{:,j}`.
  - Row `i` of `AB` is a linear combination of the **rows of `B`** weighted by the entries of row `i` of `A`: `(AB)_{i,:} = A_{i,:} * B`.
- **Direct computational cost**: computing `AB` (`m x p` times `p x n`) directly uses `m * p * n` scalar multiplications and `m * n * (p - 1)` scalar additions.

## [c3] Algebraic Properties
For matrices of compatible dimensions and scalar `c`:
- **Associative**: `(AB)C = A(BC)`.
- **Distributive**: `A(B + C) = AB + AC` and `(A + B)C = AC + BC`.
- **Scalar compatibility**: `c(AB) = (cA)B = A(cB)`.
- **Identity**: `I_m A = A` and `A I_p = A`.
- **Transpose reversal**: `(AB)^T = B^T A^T` (and `(ABC)^T = C^T B^T A^T`).
- **Trace cyclic property**: if `A` is `m x n` and `B` is `n x m`, then `tr(AB) = tr(BA) = sum_{i,j} A_{ij} B_{ji}`, even when `AB` (`m x m`) and `BA` (`n x n`) have different sizes.

## [c4] Non-Commutativity, Zero Divisors, and Edge Cases
- **Not commutative**: `AB != BA` in general. Even when `AB` is defined, `BA` may not even be defined (if `m != n`); when both are square `n x n`, `AB` and `BA` can still differ.
- **Zero divisors exist**: `AB = 0` does **NOT** imply `A = 0` or `B = 0`. Example: `A = [[1, 0], [0, 0]]`, `B = [[0, 0], [0, 1]]` gives `AB = 0`.
- **Cancellation fails**: `AB = AC` with `A != 0` does **NOT** imply `B = C`.
- **Binomial expansion fails when `AB != BA`**: `(A + B)^2 = A^2 + AB + BA + B^2`, which equals `A^2 + 2AB + B^2` **only** when `A` and `B` commute (`AB = BA`). Similarly, `(A - B)(A + B) = A^2 + AB - BA - B^2`.
- **Diagonal matrices commute**: if `D1 = diag(d1, ..., dn)` and `D2 = diag(e1, ..., en)`, then `D1 D2 = D2 D1 = diag(d1 e1, ..., dn en)`.
- **Zero-row / zero-column propagation**: if row `i` of `A` is all zeros, then row `i` of `AB` is all zeros; if column `j` of `B` is all zeros, then column `j` of `AB` is all zeros.

## [c5] Worked Example
Let `A = [[2, -1], [3, 4]]` (`2 x 2`) and `B = [[5, 0], [-2, 1]]` (`2 x 2`):
- `(AB)_{11} = (2)(5) + (-1)(-2) = 10 + 2 = 12`
- `(AB)_{12} = (2)(0) + (-1)(1) = -1`
- `(AB)_{21} = (3)(5) + (4)(-2) = 15 - 8 = 7`
- `(AB)_{22} = (3)(0) + (4)(1) = 4`
So `AB = [[12, -1], [7, 4]]`.
By contrast, `(BA)_{11} = (5)(2) + (0)(3) = 10 != 12`, confirming `AB != BA`.

## [c6] Block Multiplication, Matrix Powers, and Symmetry Rules
- **Block (partitioned) multiplication**: if `A` and `B` are partitioned into blocks such that column block sizes of `A` match row block sizes of `B`, `AB` is computed by multiplying blocks as if they were entries (preserving left-to-right order in every block product).
- **Associativity changes operation count**: for `A (10 x 2)`, `B (2 x 50)`, `C (50 x 3)`:
  - `(AB)C`: `10*2*50 + 10*50*3 = 1000 + 1500 = 2500` multiplications.
  - `A(BC)`: `2*50*3 + 10*2*3 = 300 + 60 = 360` multiplications.
  Both produce the exact same `10 x 3` matrix, but `A(BC)` does far fewer multiplications.
- **Special matrix powers**:
  - **Idempotent (`A^2 = A`)**: `A^k = A` for all integers `k >= 1`, and `(I - A)^2 = I - 2A + A^2 = I - A` is also idempotent.
  - **Involutory (`A^2 = I`)**: `A^{2k} = I` and `A^{2k+1} = A`.
  - **Nilpotent (`A^k = 0`)**: any strictly upper-triangular (or strictly lower-triangular) `n x n` matrix satisfies `A^n = 0`.
  - **Rank-1 outer product power (`A = u v^T`)**: by associativity, `A^k = (u v^T)^k = u (v^T u)^{k-1} v^T = (v^T u)^{k-1} A = (tr(A))^{k-1} A` for `k >= 1`.
- **Symmetry of products**:
  - For any real `m x n` matrix `A`, both `A^T A` (`n x n`) and `A A^T` (`m x m`) are always **symmetric** because `(A^T A)^T = A^T (A^T)^T = A^T A`.
  - If `A` and `B` are symmetric (`A^T = A`, `B^T = B`), then `(AB)^T = B^T A^T = BA`, so **`AB` is symmetric if and only if `A` and `B` commute (`AB = BA`)**.

## [c7] Common Student Misconceptions
1. **Multiplying entry-by-entry (Hadamard product)** instead of row-by-column dot products.
2. **Writing `(AB)^T = A^T B^T`** instead of reversing the order to `B^T A^T`.
3. **Expanding `(A + B)^2 = A^2 + 2AB + B^2`** without checking whether `AB = BA`.
4. **Assuming `AB = 0` implies `A = 0` or `B = 0`** (forgetting nonzero zero divisors).
5. **Reversing dimension check**: thinking `3 x 4` times `3 x 4` is defined for matrix multiplication.
6. **Using column of `A` times row of `B` for `(AB)_{ij}`** instead of row `i` of `A` times column `j` of `B`.

## [c8] Quick Reference Table
| Property / Formula | Expression | Condition |
| --- | --- | --- |
| Product size | `(m x p)(p x n) -> m x n` | Inner dimensions equal (`p`) |
| Entry `(i, j)` | `sum_{k=1}^p A_{ik} B_{kj}` | Row `i` of `A` dot col `j` of `B` |
| Transpose of product | `(AB)^T = B^T A^T` | Compatible sizes |
| Trace identity | `tr(AB) = tr(BA)` | `A` is `m x n`, `B` is `n x m` |
| Direct multiplications | `m * p * n` | Naive triple loop |
