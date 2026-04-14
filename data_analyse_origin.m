

%烟草看幅度%

clc;
clear;
close all;

%%
Nphi = 16;      %位置上的采样
NFmax = 16;     %频率点数
NVert = 552;    %高度向采样位置  24TX 23RX
Nsample=16;     %每个通道采样的次数

open_real = zeros(NFmax, NVert*Nsample,Nphi);  %clutter实部
open_imag = zeros(NFmax, NVert*Nsample,Nphi);  %clutter虚部

closed_real=zeros(NFmax,NVert*Nsample,Nphi);
closed_imag=zeros(NFmax,NVert*Nsample,Nphi);

f_start=1010e6;
f_step=50e6;

f=f_start:f_step:f_start+(NFmax-1)*f_step;

%%-------------------------read closed-------------------------------%%
fid = fopen('data_20260320_09_20_36_SCAN_CCW.dat', 'r');%创建文件路径data_20240718_13_19_50_SCAN_CCW
data1= fread(fid, 'bit16') ; %读取数据


for pp=1:Nphi
  for mm = 1:NFmax
        for nn = 1:NVert*Nsample
               closed_real(mm,nn,pp) = data1((pp-1)*NFmax*NVert*Nsample*2+(mm-1)*NVert*Nsample*2+(nn-1)*2+1);   %读取实部  
               closed_imag(mm,nn,pp) = data1((pp-1)*NFmax*NVert*Nsample*2+(mm-1)*NVert*Nsample*2+(nn-1)*2+2);   %读取虚部              
        end
   end
end
closed=closed_real-i*closed_imag;


%%---------------------------------------------------------------%%
closed_in=closed;
%%-----------------------合并数据---------------------------------%%

temp= reshape(closed_in, NFmax, Nsample, NVert, Nphi);
temp_out=sum(temp,2)./Nsample;
closed_out=squeeze(temp_out(:,1,:,:));



for ii=1:16
figure(ii)
closed_out_abs=abs(fft(squeeze(closed_out(:,:,ii))));
imagesc(closed_out_abs);
max_out(ii)=max(max(closed_out_abs));
colorbar; 
end

figure(19)
plot(max_out(1:end),'r');     



%烟草看幅度%