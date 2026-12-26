;; 精确有理数内核：每个 i64 打包 (int32 分子 << 32) | (uint32 分母)
;; 供专家系统在浏览器内做四则/乘方/比较，JS 层负责规则、正则与排版。
(module
  (func $abs (param $x i32) (result i32)
    (if (result i32) (i32.lt_s (local.get $x) (i32.const 0))
      (then (i32.sub (i32.const 0) (local.get $x)))
      (else (local.get $x))))

  (func $gcd (param $a i32) (param $b i32) (result i32)
    (local $t i32)
    (local.set $a (call $abs (local.get $a)))
    (local.set $b (call $abs (local.get $b)))
    (block $done
      (loop $loop
        (br_if $done (i32.eqz (local.get $b)))
        (local.set $t (i32.rem_u (local.get $a) (local.get $b)))
        (local.set $a (local.get $b))
        (local.set $b (local.get $t))
        (br $loop)))
    (if (result i32) (i32.eqz (local.get $a))
      (then (i32.const 1)) (else (local.get $a))))

  (func $pack (param $n i32) (param $d i32) (result i64)
    (i64.or
      (i64.shl (i64.extend_i32_s (local.get $n)) (i64.const 32))
      (i64.and (i64.extend_i32_u (local.get $d)) (i64.const 0xffffffff))))

  (func $num (param $x i64) (result i32)
    (i32.wrap_i64 (i64.shr_s (local.get $x) (i64.const 32))))
  (func $den (param $x i64) (result i32)
    (i32.wrap_i64 (i64.and (local.get $x) (i64.const 0xffffffff))))

  (func $norm (param $x i64) (result i64)
    (local $n i32) (local $d i32) (local $g i32)
    (local.set $n (call $num (local.get $x)))
    (local.set $d (call $den (local.get $x)))
    (if (i32.eqz (local.get $d)) (then (return (call $pack (i32.const 0) (i32.const 0)))))
    (if (i32.lt_s (local.get $d) (i32.const 0))
      (then (local.set $n (i32.sub (i32.const 0) (local.get $n)))
            (local.set $d (i32.sub (i32.const 0) (local.get $d)))))
    (local.set $g (call $gcd (local.get $n) (local.get $d)))
    (call $pack (i32.div_s (local.get $n) (local.get $g))
                (i32.div_s (local.get $d) (local.get $g))))

  (func $add (param $a i64) (param $b i64) (result i64)
    (call $norm (call $pack
      (i32.add (i32.mul (call $num (local.get $a)) (call $den (local.get $b)))
               (i32.mul (call $num (local.get $b)) (call $den (local.get $a))))
      (i32.mul (call $den (local.get $a)) (call $den (local.get $b))))))

  (func $sub (param $a i64) (param $b i64) (result i64)
    (call $norm (call $pack
      (i32.sub (i32.mul (call $num (local.get $a)) (call $den (local.get $b)))
               (i32.mul (call $num (local.get $b)) (call $den (local.get $a))))
      (i32.mul (call $den (local.get $a)) (call $den (local.get $b))))))

  (func $mul (param $a i64) (param $b i64) (result i64)
    (call $norm (call $pack
      (i32.mul (call $num (local.get $a)) (call $num (local.get $b)))
      (i32.mul (call $den (local.get $a)) (call $den (local.get $b))))))

  (func $div (param $a i64) (param $b i64) (result i64)
    (call $norm (call $pack
      (i32.mul (call $num (local.get $a)) (call $den (local.get $b)))
      (i32.mul (call $den (local.get $a)) (call $num (local.get $b))))))

  (func $pow (param $a i64) (param $e i32) (result i64)
    (local $i i32) (local $n i32) (local $r i64)
    (if (i32.eqz (call $num (local.get $a))) (then (return (call $pack (i32.const 0) (i32.const 1)))))
    (local.set $r (local.get $a))
    (if (i32.lt_s (local.get $e) (i32.const 0))
      (then (local.set $n (i32.sub (i32.const 0) (local.get $e)))
            (local.set $r (call $pack (call $den (local.get $a)) (call $num (local.get $a)))))
      (else (local.set $n (local.get $e))))
    (local.set $i (i32.const 1))
    (block $done
      (loop $loop
        (br_if $done (i32.ge_s (local.get $i) (local.get $n)))
        (local.set $r (call $mul (local.get $r) (local.get $a)))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $loop)))
    (call $norm (local.get $r)))

  (func $cmp (param $a i64) (param $b i64) (result i32)
    (local $l i32)
    (local.set $l (i32.sub
      (i32.mul (call $num (local.get $a)) (call $den (local.get $b)))
      (i32.mul (call $num (local.get $b)) (call $den (local.get $a)))))
    (if (result i32) (i32.lt_s (local.get $l) (i32.const 0))
      (then (i32.const -1))
      (else (if (result i32) (i32.gt_s (local.get $l) (i32.const 0))
        (then (i32.const 1)) (else (i32.const 0))))))

  (func $max (param $a i64) (param $b i64) (result i64)
    (if (result i64) (i32.ge_s (call $cmp (local.get $a) (local.get $b)) (i32.const 0))
      (then (local.get $a)) (else (local.get $b))))
  (func $min (param $a i64) (param $b i64) (result i64)
    (if (result i64) (i32.le_s (call $cmp (local.get $a) (local.get $b)) (i32.const 0))
      (then (local.get $a)) (else (local.get $b))))
  (func $rabs (param $a i64) (result i64)
    (call $pack (call $abs (call $num (local.get $a))) (call $den (local.get $a))))
  (func $tofloat (param $a i64) (result f64)
    (f64.div (f64.convert_i32_s (call $num (local.get $a)))
             (f64.convert_i32_u (call $den (local.get $a)))))
  (func $isint (param $a i64) (result i32)
    (i32.eq (call $den (local.get $a)) (i32.const 1)))

  (export "pack" (func $pack))
  (export "num" (func $num))
  (export "den" (func $den))
  (export "norm" (func $norm))
  (export "add" (func $add))
  (export "sub" (func $sub))
  (export "mul" (func $mul))
  (export "div" (func $div))
  (export "pow" (func $pow))
  (export "cmp" (func $cmp))
  (export "max" (func $max))
  (export "min" (func $min))
  (export "abs" (func $rabs))
  (export "tofloat" (func $tofloat))
  (export "isint" (func $isint))
)
