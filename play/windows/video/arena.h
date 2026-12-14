#pragma once
#include "arena_match.h"
#include <wincodec.h>

// Fixed data filenames, decoded once. No files are written to the client.
struct ArenaImage {
    unsigned width=0,height=0;
    std::vector<std::uint8_t> pixels;
    void read(const fs::path& path, bool jpg) {
        if (fs::file_size(path)>40u*1024u*1024u) throw std::runtime_error("arena size");
        com_ptr<IWICImagingFactory> factory;
        check_hresult(CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,
                                      __uuidof(IWICImagingFactory),factory.put_void()));
        com_ptr<IWICBitmapDecoder> decoder;
        check_hresult(factory->CreateDecoderFromFilename(path.c_str(),nullptr,GENERIC_READ,
                                                        WICDecodeMetadataCacheOnDemand,decoder.put()));
        GUID format{};
        check_hresult(decoder->GetContainerFormat(&format));
        if (!IsEqualGUID(format,jpg?GUID_ContainerFormatJpeg:GUID_ContainerFormatPng))
            throw std::runtime_error("arena format");
        com_ptr<IWICBitmapFrameDecode> bitmap;
        check_hresult(decoder->GetFrame(0,bitmap.put()));
        check_hresult(bitmap->GetSize(&width,&height));
        if (width<160 || height<90 || width>4096 || height>4096 || width*height>10000000)
            throw std::runtime_error("arena dimensions");
        com_ptr<IWICFormatConverter> convert;
        check_hresult(factory->CreateFormatConverter(convert.put()));
        check_hresult(convert->Initialize(bitmap.get(),GUID_WICPixelFormat32bppBGRA,
            WICBitmapDitherTypeNone,nullptr,0.,WICBitmapPaletteTypeCustom));
        pixels.resize(width*height*4u);
        check_hresult(convert->CopyPixels(nullptr,width*4u,UINT(pixels.size()),pixels.data()));
    }
};
