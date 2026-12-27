"""GPU'nun PyTorch tarafından görüldüğünü test eder."""
import time

import torch

print(f"PyTorch sürümü      : {torch.__version__}")
print(f"CUDA (derleme)      : {torch.version.cuda}")
print(f"CUDA kullanılabilir : {torch.cuda.is_available()}")

if not torch.cuda.is_available():
    raise SystemExit("HATA: GPU görülmüyor. CPU sürümü kurulmuş olabilir.")

props = torch.cuda.get_device_properties(0)
print(f"GPU                 : {props.name}")
print(f"VRAM                : {props.total_memory / 1024**3:.1f} GB")
print(f"cuDNN               : {torch.backends.cudnn.version()}")

# Küçük bir hız testi: 4096x4096 matris çarpımı (GPU vs CPU)
a = torch.randn(4096, 4096)
b = torch.randn(4096, 4096)
t = time.perf_counter(); a @ b; cpu_t = time.perf_counter() - t

a, b = a.cuda(), b.cuda()
a @ b; torch.cuda.synchronize()  # ısınma
t = time.perf_counter(); a @ b; torch.cuda.synchronize(); gpu_t = time.perf_counter() - t

print(f"Matris çarpımı      : CPU {cpu_t*1000:.0f} ms | GPU {gpu_t*1000:.1f} ms "
      f"(~{cpu_t/gpu_t:.0f}x hızlı)")
print("GPU testi BAŞARILI.")
